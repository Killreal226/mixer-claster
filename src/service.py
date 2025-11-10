from collections import deque

from src.manager import Manager
from src.schemas import AddressMarkup, AddressName, AddressType


THRESHOLD_CTRP_MIXER = 100


class Service_2:
    """
    Итеративная версия сервиса без рекурсии.
    Использует очередь для обработки транзакций (BFS подход).
    """

    def __init__(self, manager: Manager, tx_root: str):
        self._manager = manager
        self._tx_root = tx_root
        self._is_historical = False
        self._processed_txs = set()
        self._processed_addresses = set()
        self._tx_queue = deque()

    async def run(self) -> None:
        """Запускает процесс разметки транзакций миксера."""
        # Инициализируем очередь с корневой транзакцией
        self._tx_queue.append(self._tx_root)

        # Обрабатываем транзакции пока очередь не пуста
        while self._tx_queue:
            tx_hash = self._tx_queue.popleft()

            # Пропускаем уже обработанные транзакции
            if tx_hash in self._processed_txs:
                continue

            await self._process_mixer_tx(tx_hash)
            self._processed_txs.add(tx_hash)

    async def _process_mixer_tx(self, tx_hash: str) -> None:
        """Обрабатывает одну транзакцию миксера."""
        data = await self._manager.click_repo.get_tx_counterparties(
            tx_hash
        )
        senders = data[data['role'] == 'send']['address'].tolist()
        receivers = data[data['role'] == 'recv']['address'].tolist()

        await self._process_counterparties(
            senders,
            expected_role='recv',
            deposit_name=AddressName.mixer_deposit,
            process_members_fn=self._process_input_members
        )
        await self._process_counterparties(
            receivers,
            expected_role='send',
            deposit_name=AddressName.mixer_withdrawal,
            process_members_fn=self._process_output_members
        )

    async def _process_counterparties(
        self,
        addresses: list[str],
        expected_role: str,
        deposit_name: AddressName,
        process_members_fn
    ) -> None:
        """
        Обрабатывает контрагентов транзакции.

        Args:
            addresses: Список адресов для обработки
            expected_role: Ожидаемая роль ('send' или 'recv')
            deposit_name: Имя для адреса депозита
            process_members_fn: Функция для обработки участников
        """
        # Фильтруем уже обработанные адреса
        addresses = [
            addr for addr in addresses
            if addr not in self._processed_addresses
        ]
        if not addresses:
            return

        # Получаем транзакции для всех адресов
        txs = await self._manager.click_repo.get_txs(addresses)
        markups = []

        for address, group in txs.groupby('address'):
            if address in self._processed_addresses:
                continue

            # Проверяем транзакции адреса
            for _, row in group.iterrows():
                if row['role'] == expected_role:
                    is_mixer = self._is_mixer_address(row)

                    if is_mixer:
                        # Это транзитный адрес миксера
                        markups.append(AddressMarkup(
                            address=address,
                            address_name=AddressName.mixer_transit,
                            type=AddressType.mixer
                        ))
                        self._processed_addresses.add(address)
                        # Добавляем транзакцию в очередь вместо рекурсии
                        if row['hash'] not in self._processed_txs:
                            self._tx_queue.append(row['hash'])
                    else:
                        # Это депозитный/withdrawal адрес миксера
                        markups.append(AddressMarkup(
                            address=address,
                            address_name=deposit_name,
                            type=AddressType.mixer
                        ))
                        self._processed_addresses.add(address)
                        # Обрабатываем членов (они не идут в очередь)
                        if row['hash'] not in self._processed_txs:
                            await process_members_fn(row['hash'])
                            self._processed_txs.add(row['hash'])
                    break

        # Сохраняем разметку батчем
        if markups:
            await self._manager.postgres_repo.insert_many(
                'unified_addresses',
                [m.model_dump() for m in markups],
                on_conflict=['address']
            )

    def _is_mixer_address(self, tx_row) -> bool:
        """Проверяет, является ли адрес миксером."""
        return (
            tx_row['inputs_count'] > THRESHOLD_CTRP_MIXER and
            tx_row['outputs_count'] > THRESHOLD_CTRP_MIXER
        )

    async def _process_input_members(self, tx_hash: str) -> None:
        """Обрабатывает входящих участников (отправителей)."""
        data = await self._manager.click_repo.get_tx_counterparties(
            tx_hash
        )
        members_addresses = (
            data[data['role'] == 'send']['address'].tolist()
        )

        if not members_addresses:
            return

        # Фильтруем уже обработанные
        new_members = [
            addr for addr in members_addresses
            if addr not in self._processed_addresses
        ]
        if not new_members:
            return

        self._processed_addresses.update(new_members)

        markups = [
            AddressMarkup(
                address=addr,
                address_name=AddressName.input_member,
                type=AddressType.user
            )
            for addr in new_members
        ]

        await self._manager.postgres_repo.insert_many(
            'unified_addresses',
            [m.model_dump() for m in markups],
            on_conflict=['address']
        )

    async def _process_output_members(self, tx_hash: str) -> None:
        """Обрабатывает выходных участников (получателей)."""
        data = await self._manager.click_repo.get_tx_counterparties(
            tx_hash
        )
        receivers = data[data['role'] == 'recv']['address'].tolist()

        if not receivers:
            return

        # Если получателей >= 2, проверяем, не являются ли они миксерами
        if len(receivers) >= 2:
            txs = await self._manager.click_repo.get_txs(receivers)
            members_addresses = []

            for address, group in txs.groupby('address'):
                # Проверяем, является ли адрес миксером
                is_mixer = False
                for _, row in group.iterrows():
                    if self._is_mixer_address(row):
                        is_mixer = True
                        self._processed_addresses.add(address)
                        break

                # Если не миксер, добавляем в участники
                if not is_mixer:
                    members_addresses.append(address)
        else:
            # Если получатель один, он точно участник
            members_addresses = receivers

        # Фильтруем уже обработанные
        new_members = [
            addr for addr in members_addresses
            if addr not in self._processed_addresses
        ]
        if not new_members:
            return

        self._processed_addresses.update(new_members)

        markups = [
            AddressMarkup(
                address=addr,
                address_name=AddressName.output_member,
                type=AddressType.user
            )
            for addr in new_members
        ]

        await self._manager.postgres_repo.insert_many(
            'unified_addresses',
            [m.model_dump() for m in markups],
            on_conflict=['address']
        )
