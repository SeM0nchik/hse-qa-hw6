import base64
import struct
from typing import ClassVar

# ObjectOutputStream descriptors for the three numeric wrappers in the wire format.
# Each value ends the stream as a fixed-size big-endian scalar.
_JAVA_NUMBER = bytes.fromhex(
    "787200106a6176612e6c616e672e4e756d62657286ac951d0b94e08b0200007870"
)
_JAVA_LONG = (
    bytes.fromhex(
        "aced00057372000e6a6176612e6c616e672e4c6f6e673b8be490"
        "cc8f23df0200014a000576616c7565"
    )
    + _JAVA_NUMBER
)
_JAVA_DOUBLE = (
    bytes.fromhex(
        "aced0005737200106a6176612e6c616e672e446f75626c6580b3"
        "c24a296bfb0402000144000576616c7565"
    )
    + _JAVA_NUMBER
)
_JAVA_INTEGER = (
    bytes.fromhex(
        "aced0005737200116a6176612e6c616e672e496e746567657212"
        "e2a0a4f781873802000149000576616c7565"
    )
    + _JAVA_NUMBER
)
_NUMBER_FORMATS = (
    (_JAVA_LONG, struct.Struct(">q")),
    (_JAVA_DOUBLE, struct.Struct(">d")),
    (_JAVA_INTEGER, struct.Struct(">i")),
)


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: object = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"
        return f"{self.code}|2|{self._response_to_string(self.body)}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        return cls._parse(string, depth=0)

    @classmethod
    def _parse(cls, string: str, depth: int) -> "OperationResponse":
        code_text, separator, body_text = string.partition("|")
        try:
            code = int(code_text)
            if code < 0:
                raise ValueError("Negative operation code")
            body = cls._parse_body(body_text, depth) if separator else None
        except ValueError:
            return cls(cls.UNDEFINED_ERROR, string)
        return cls(code, body)

    @classmethod
    def _parse_body(cls, body_text: str, depth: int) -> object:
        mode, separator, payload = body_text.partition("|")
        if not separator:
            raise ValueError("Missing body separator")
        if mode == "1":
            return payload
        if mode == "2":
            return cls._response_from_string(payload)
        if mode == "3" and depth < 32:
            return cls._parse(payload, depth + 1)
        raise ValueError("Unsupported or too deeply nested response")

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        return message if self.body is None else f"{message}[{self.body}]"

    @staticmethod
    def _response_to_string(value: object) -> str:
        if type(value) is int:
            data = _JAVA_LONG + struct.pack(">q", value)
        elif type(value) is float:
            data = _JAVA_DOUBLE + struct.pack(">d", value)
        else:
            raise TypeError("Expected a numeric Java response body")
        return base64.b64encode(data).decode("ascii")

    @staticmethod
    def _response_from_string(string: str) -> int | float:
        data = base64.b64decode(string, validate=True)
        for header, fmt in _NUMBER_FORMATS:
            if len(data) == len(header) + fmt.size and data.startswith(header):
                return fmt.unpack_from(data, len(header))[0]
        raise ValueError("Unsupported Java number")


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
