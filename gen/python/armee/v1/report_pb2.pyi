from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Severity(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SEVERITY_UNSPECIFIED: _ClassVar[Severity]
    SEVERITY_INFO: _ClassVar[Severity]
    SEVERITY_SUSPECT: _ClassVar[Severity]
    SEVERITY_SERIOUS: _ClassVar[Severity]
    SEVERITY_CRITICAL: _ClassVar[Severity]

class Reaction(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    REACTION_UNSPECIFIED: _ClassVar[Reaction]
    REACTION_NONE: _ClassVar[Reaction]
    REACTION_ISOLATED_HOST: _ClassVar[Reaction]
    REACTION_BLOCKED_SOURCE: _ClassVar[Reaction]
    REACTION_KILLED_SESSION: _ClassVar[Reaction]
SEVERITY_UNSPECIFIED: Severity
SEVERITY_INFO: Severity
SEVERITY_SUSPECT: Severity
SEVERITY_SERIOUS: Severity
SEVERITY_CRITICAL: Severity
REACTION_UNSPECIFIED: Reaction
REACTION_NONE: Reaction
REACTION_ISOLATED_HOST: Reaction
REACTION_BLOCKED_SOURCE: Reaction
REACTION_KILLED_SESSION: Reaction

class Location(_message.Message):
    __slots__ = ("host", "zone", "source")
    HOST_FIELD_NUMBER: _ClassVar[int]
    ZONE_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    host: str
    zone: str
    source: str
    def __init__(self, host: _Optional[str] = ..., zone: _Optional[str] = ..., source: _Optional[str] = ...) -> None: ...

class Report(_message.Message):
    __slots__ = ("report_id", "sender_id", "observed_at", "severity", "location", "rule", "summary", "reaction", "attack_technique", "details")
    class DetailsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    REPORT_ID_FIELD_NUMBER: _ClassVar[int]
    SENDER_ID_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    SEVERITY_FIELD_NUMBER: _ClassVar[int]
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    RULE_FIELD_NUMBER: _ClassVar[int]
    SUMMARY_FIELD_NUMBER: _ClassVar[int]
    REACTION_FIELD_NUMBER: _ClassVar[int]
    ATTACK_TECHNIQUE_FIELD_NUMBER: _ClassVar[int]
    DETAILS_FIELD_NUMBER: _ClassVar[int]
    report_id: str
    sender_id: str
    observed_at: _timestamp_pb2.Timestamp
    severity: Severity
    location: Location
    rule: str
    summary: str
    reaction: Reaction
    attack_technique: str
    details: _containers.ScalarMap[str, str]
    def __init__(self, report_id: _Optional[str] = ..., sender_id: _Optional[str] = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., severity: _Optional[_Union[Severity, str]] = ..., location: _Optional[_Union[Location, _Mapping]] = ..., rule: _Optional[str] = ..., summary: _Optional[str] = ..., reaction: _Optional[_Union[Reaction, str]] = ..., attack_technique: _Optional[str] = ..., details: _Optional[_Mapping[str, str]] = ...) -> None: ...
