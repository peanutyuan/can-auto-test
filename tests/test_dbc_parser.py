"""Tests for DBC parser."""
import pytest

from core.dbc_parser import DbcParser
from core.models import SignalType


def test_parse_sample_dbc():
    parser = DbcParser("tests/fixtures/sample.dbc")
    parser.load()
    signals = parser.parse_signals()
    assert len(signals) > 0
    sig = signals[0]
    assert sig.name
    assert sig.message_id >= 0
    assert sig.length > 0
    assert sig.signal_type in SignalType


def test_get_message_by_id():
    parser = DbcParser("tests/fixtures/sample.dbc")
    parser.load()
    msg = parser.get_message_by_id(0x123)
    assert msg is not None
    assert msg.name == "TestMessage"


def test_get_message_by_name():
    parser = DbcParser("tests/fixtures/sample.dbc")
    parser.load()
    msg = parser.get_message_by_name("TestMessage")
    assert msg is not None
    assert msg.frame_id == 0x123
