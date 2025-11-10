from enum import Enum
from pydantic import BaseModel


class AddressName(str, Enum):
    mixer_transit = 'mixer_transit'
    mixer_deposit = 'mixer_deposit'
    mixer_withdrawal = 'mixer_withdrawal'
    input_member = 'input_member'
    output_member = 'output_member'


class AddressType(str, Enum):
    mixer = 'mixer'
    user = 'user'


class AddressMarkup(BaseModel):
    address: str
    address_name: AddressName
    type: AddressType
    source: str = 'case_mixer'
