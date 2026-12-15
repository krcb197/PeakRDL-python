"""
peakrdl-python is a tool to generate Python Register Access Layer (RAL) from SystemRDL
Copyright (C) 2021 - 2026

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Lesser General Public License as 
published by the Free Software Foundation, either version 3 of 
the License, or (at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Lesser General Public License for more details.

You should have received a copy of the GNU Lesser General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.

A set of utility functions that perform supplementary processing on a node in a compiled
system RDL dataset.
"""
import textwrap
from collections.abc import Iterable
from itertools import filterfalse
from typing import Optional, Protocol

from systemrdl.node import (AddressableNode, FieldNode, MemNode, Node, RegNode,
                            SignalNode)
from systemrdl.rdltypes.user_enum import UserEnumMeta

from .lib.utility_functions import calculate_bitmask
from .sim_lib.field import FieldType


class HideNodeCallback(Protocol):
    """
    Callback function that determines whether a node should be hidden or not, this is intended
    to be used with the RegEX check on the node name
    """
    # pylint: disable=too-few-public-methods
    def __call__(self, node: Node) -> bool:
        pass

class ShowUDPCallback(Protocol):
    """
    Callback function that determines whether a UDP on a node shown, this is intended
    to be used with the RegEX check or list of names
    """
    # pylint: disable=too-few-public-methods
    def __call__(self, udp_name: str) -> bool:
        pass


def hide_based_on_property(node: Node, show_hidden: bool) -> bool:
    """
    Used to determine if a node should be hidden based on the ''python_hide'' User Defined Property

    Args:
        node: a system RDL node
        show_hidden: a boolean to indicate that the property should be ignored

    Returns:
        True if the node should be hidden
    """
    return node.get_property('python_hide', default=False) and not show_hidden


def get_table_block(  node: Node, skip_systemrdl_name_and_desc_in_docstring:bool) -> str:
    """
    Converts the documentation for a systemRDL node into a nicely formatted table that can be
    inserted into the docstring of the class

    Args:
        node: node to be analysed

    Returns:
        A string that represents a sphinx table
    """
    if skip_systemrdl_name_and_desc_in_docstring:
        return ''

    row_break = '+--------------+' \
                '-------------------------------------------------------------------------+'
    if ('name' in node.list_properties()) or ('desc' in node.list_properties()):
        table_strs = [row_break,
                      '| SystemRDL    |'
                      ' Value                                                                   |',
                      '| Field        |'
                      '                                                                         |',
                      '+==============+'
                      '=========================================================================+']
        if 'name' in node.list_properties():
            table_strs.append("| Name         | .. raw:: html".ljust(88, ' ') + ' |')
            table_strs.append("|              | ".ljust(88, ' ') + ' |')
            html_name = node.get_html_name()
            if html_name is None:
                raise ValueError('html name should not be None')
            # the replacement of a triple quote is needed to prevent a triple quote in the
            # systemRDL name field allowing the string to become executable code which can cause
            # issues with code or a security issue at worst
            name_rows = textwrap.wrap(html_name.replace("\"\"\"", "&quot&quot&quot"),
                                      width=88,
                                      initial_indent="|              |      ",
                                      subsequent_indent="|              |      ")
            for name_row in name_rows:
                table_strs.append(name_row.ljust(88, ' ') + ' |')
            table_strs.append(row_break)

        if 'desc' in node.list_properties():
            table_strs.append("| Description  | .. raw:: html".ljust(88, ' ') + ' |')
            table_strs.append("|              | ".ljust(88, ' ') + ' |')
            html_desc = node.get_html_desc()
            if html_desc is None:
                raise ValueError('html name should not be None')
            # the replacement of a triple quote is needed to prevent a triple quote in the
            # systemRDL desc field allowing the string to become executable code which can cause
            # issues with code or a security issue at worst
            desc_rows = textwrap.wrap(html_desc.replace("\"\"\"", "&quot&quot&quot"),
                                      width=88,
                                      initial_indent="|              |      ",
                                      subsequent_indent="|              |      ")
            for desc_row in desc_rows:
                table_strs.append(desc_row.ljust(88, ' ') + ' |')
            table_strs.append(row_break)

        return_string = '\n'.join(table_strs)
    else:
        return_string = ''

    return return_string


def get_field_bitmask_int(node: FieldNode) -> int:
    """
    Integer bitmask for a field

    Args:
        node: node to be analysed

    Returns:
        bitmask as a string prefixed by 0x

    """

    if not isinstance(node, FieldNode):
        raise TypeError(f'node is not a {type(FieldNode)} got {type(node)}')

    return calculate_bitmask(high=node.high, low=node.low)


def get_field_bitmask_hex_string(node: FieldNode) -> str:
    """
    Hexadecimal bitmask for a field

    Args:
        node: node to be analysed

    Returns:
        bitmask as a string prefixed by 0x

    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'node is not a {type(FieldNode)} got {type(node)}')
    bitmask = get_field_bitmask_int(node)
    return f'0x{bitmask:X}'


def get_field_inv_bitmask_hex_string(node: FieldNode) -> str:
    """
    Hexadecimal for the inverse bitmask for a field

    Args:
        node: node to be analysed

    Returns:
        inverse bitmask as a string prefixed by 0x

    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'node is not a {type(FieldNode)} got {type(node)}')
    if not isinstance(node.parent, RegNode):
        raise TypeError(f'node.parent is not a {type(RegNode)} got {type(node)}')
    reg_bitmask = (2 ** (node.parent.size * 8)) - 1
    inv_bitmask = reg_bitmask ^ get_field_bitmask_int(node)
    return f'0x{inv_bitmask:X}'


def get_field_max_value_hex_string(node: FieldNode) -> str:
    """
    Hexadecimal for the maximum value that can be represented in a field

    Args:
        node: node to be analysed

    Returns:
        bitmask as a string prefixed by 0x

    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'node is not a {type(FieldNode)} got {type(node)}')
    max_value = ((2 ** (node.high - node.low + 1)) - 1)
    return f'0x{max_value:X}'


def uses_enum(node: AddressableNode) -> bool:
    """
    analyses a node to determine if there are any enumerations used by descendant fields

    Args:
        node: node to analysed

    Returns: True if there are enumeration used, otherwise False
    """
    for child_node in node.descendants():
        if isinstance(child_node, FieldNode):
            if 'encode' in child_node.list_properties():
                return_value = True
                break
    else:
        return_value = False

    return return_value


def get_reg_max_value_hex_string(node: RegNode) -> str:
    """
    Hexadecimal for the maximum value that can be represented in a register

    Args:
        node: node to be analysed

    Returns:
        bitmask as a string prefixed by 0x

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a {type(RegNode)} got {type(node)}')

    max_value = ((2 ** (node.size * 8)) - 1)
    return f'0x{max_value:X}'

def get_reg_fields(node: RegNode, hide_node_callback: HideNodeCallback) -> Iterable[FieldNode]:
    """
    Iterable that yields all the fields from the reg node

    Args:
        node: node to be analysed
        hide_node_callback: callback to determine if the node should be hidden

    Yields:
        fields

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a RegNode got {type(node)}')

    return filterfalse(hide_node_callback, node.fields())


def get_reg_writable_fields(node: RegNode,
                            hide_node_callback: HideNodeCallback) -> Iterable[FieldNode]:
    """
    Iterable that yields all the writable fields from the reg node

    Args:
        node: node to be analysed
        hide_node_callback: callback to determine if the node should be hidden

    Yields:
        writeable fields

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a {type(RegNode)} got {type(node)}')

    return filter(lambda x: x.is_sw_writable,
                  get_reg_fields(node=node, hide_node_callback=hide_node_callback))


def get_reg_readable_fields(node: RegNode,
                            hide_node_callback: HideNodeCallback) -> Iterable[FieldNode]:
    """
    Iterable that yields all the readable fields from the reg node

    Args:
        node: node to be analysed
        hide_node_callback: callback to determine if the node should be hidden

    Yields:
        readable fields

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a {type(RegNode)} got {type(node)}')

    return filter(lambda x: x.is_sw_readable,
                  get_reg_fields(node=node, hide_node_callback=hide_node_callback))

def get_reg_accesswidth(node: RegNode) -> int:
    """
    Determine register access width in bits, with a default based on the size of the register

    Args:
        node: node to be analysed

    Returns:
        register access width in bits

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a {type(RegNode)} got {type(node)}')

    if 'accesswidth' in node.list_properties():
        return node.get_property('accesswidth')
    return node.size*8

def get_reg_regwidth(node: RegNode) -> int:
    """
    Determine register regwidth in bits, with a default based on the size of the register

    Args:
        node: node to be analysed

    Returns:
        register regwidth in bits

    """
    if not isinstance(node, RegNode):
        raise TypeError(f'node is not a {type(RegNode)} got {type(node)}')

    if 'regwidth' in node.list_properties():
        return node.get_property('regwidth')
    return node.size*8


def uses_memory(node: AddressableNode) -> bool:
    """
    analyses a node to determine if there are any memories used by descendants

    Args:
        node: node to analysed

    Returns: True if there are memories used
    """
    for child_node in node.descendants():
        if isinstance(child_node, MemNode):
            return_value = True
            break
    else:
        return_value = False

    return return_value


def get_memory_max_entry_value_hex_string(node: MemNode) -> str:
    """
    Hexadecimal for the maximum value that can be represented in a register

    Args:
        node: node to be analysed

    Returns:
        bitmask as a string prefixed by 0x

    """
    if not isinstance(node, MemNode):
        raise TypeError(f'node is not a {type(MemNode)} got {type(node)}')

    max_value = ((2 ** (node.get_property('memwidth'))) - 1)
    return f'0x{max_value:X}'


def get_memory_width_bytes(node: MemNode) -> int:
    """
    width of the memory in bytes

    Args:
        node: node to be analysed

    Returns:
        width in bytes

    """
    if not isinstance(node, MemNode):
        raise TypeError(f'node is not a {type(MemNode)} got {type(node)}')

    return node.size // node.get_property('mementries')

def get_memory_accesswidth(node: MemNode) -> int:
    """
    Determine register access width in bits, with a default based on the size of the register

    Args:
        node: node to be analysed

    Returns:
        register access width in bits

    """
    if not isinstance(node, MemNode):
        raise TypeError(f'node is not a {type(MemNode)} got {type(node)}')

    if 'accesswidth' in node.list_properties():
        return node.get_property('accesswidth')
    return node.get_property('memwidth')


def get_field_default_value(node: FieldNode) -> Optional[int]:
    """
    Default (reset) value of the field.
    None if the field is not reset or if the reset value is a signal that can be in an unknown
    state
    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'node is not a {type(FieldNode)} got {type(node)}')

    value = node.get_property('reset')

    if value is None:
        return None

    if isinstance(value, int):

        return value

    if isinstance(value, (FieldNode, SignalNode)):
        # if the node resets to an external signal or value of another field, there is no
        # knowledge the code can have of this state and it gets treated as None
        return None

    raise TypeError(f'unhandled type for field default type={type(value)}')


def get_enum_values(enum: UserEnumMeta) -> list[int]:
    """

    Args:
        enum: a field enum

    Returns: A list of all the values for an enum

    """
    if not isinstance(enum, UserEnumMeta):
        raise TypeError(f'node is not a {type(UserEnumMeta)} got {type(enum)}')

    return [e.value for e in enum]


def get_properties_to_include(node: Node, udp_to_include_callback: ShowUDPCallback) -> list[str]:
    """
    Provide a list of the User Defined Properties to include in the Register Model for a given
    Node, based on a call back

    Args:
        node: the system rdl node to examine the properties of
        udp_to_include_callback: a function that determines whether to include a UDP ot not

    Returns:
        list of properties
    """
    nodal_properties = node.list_properties(include_udp=True, include_native=False)
    return list(filter(udp_to_include_callback, nodal_properties))

def is_encoded_field(node: FieldNode) -> bool:
    """
    Determines if a field node is encoded (using an enumerated value)
    Args:
        node:

    Returns: True if encoded
    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'This should only be called on an FieldNode, got {type(node)}')
    return 'encode' in node.list_properties()

def full_slice_accessor(node: AddressableNode) -> str:
    """
    Provides a node full access slice, for example if the node has 3 dimensions, this function
    return "[:,:,:]"
    """
    if not node.is_array:
        raise RuntimeError('node is expected to be an array')
    dimensions = node.array_dimensions
    if dimensions is None:
        raise RuntimeError('array node should have dimensions')
    return '[' + ','.join([':' for _ in range(len(dimensions))]) + ']'

def simulator_field_definition(node: FieldNode) -> str:
    """
    Based on whether the field is readable and/or writeable, returns the value of the FieldType
    to use
    """
    if not isinstance(node, FieldNode):
        raise TypeError(f'This should only be called on an FieldNode, got {type(node)}')

    if node.is_sw_readable and node.is_sw_writable:
        return FieldType.READWRITE.name

    if node.is_sw_readable and not node.is_sw_writable:
        return FieldType.READONLY.name

    if not node.is_sw_readable and node.is_sw_writable:
        return FieldType.WRITEONLY.name

    raise RuntimeError('Encountered a field node that was neither readable or writable')

def node_iterator_entry(node: AddressableNode) -> str:
    """
    The NodeIterators in the lib_test requires all the children of a node to be presented in the
    following format:
    - non-array node: str of the name inst name from the system RDL
    - array node: a tuple with the inst name and the length
    """
    if node.is_array:
        dimensions = node.array_dimensions
        if dimensions is None:
            raise RuntimeError('array node should have dimensions')
        return f"('{node.inst_name}', {str(dimensions)})"

    return "'" + node.inst_name + "'"
