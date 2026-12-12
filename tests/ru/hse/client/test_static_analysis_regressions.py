from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize(
    ("payload", "value"),
    [
        (
            "rO0ABXNyAA5qYXZhLmxhbmcuTG9uZzuL5JDMjyPfAgABSgAFdmFsdWV4cgAQ"
            "amF2YS5sYW5nLk51bWJlcoaslR0LlOCLAgAAeHAAAAAAAAAAAQ==",
            1,
        ),
        (
            "rO0ABXNyABBqYXZhLmxhbmcuRG91YmxlgLPCSilr+wQCAAFEAAV2YWx1ZXhy"
            "ABBqYXZhLmxhbmcuTnVtYmVyhqyVHQuU4IsCAAB4cD/wAAAAAAAA",
            1.0,
        ),
    ],
)
def test_java_numeric_wire_format(payload, value):
    message = f"0|2|{payload}"

    response = OperationResponse.from_string(message)

    assert response.code == OperationResponse.SUCCEED
    assert type(response.body) is type(value)
    assert response.body == value
    assert response.to_result_string() == message


@pytest.mark.parametrize("message", ["0|2|invalid!", "0|1", "0|8|ignored", "-1"])
def test_malformed_wire_response_is_reported(message):
    response = OperationResponse.from_string(message)

    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == message


def test_nested_response_and_exception_with_body():
    original = "4|3|5|1|details|preserved"
    response = OperationResponse.from_string(original)
    error = OperationException(response)

    assert error.to_result_string() == original
    assert str(error).endswith("[UNDEFINED ERROR[details|preserved]]")


def test_withdraw_preserves_wire_request_and_checks_http_status():
    http_response = Mock(text="0")
    client = ApiClient("https://example.test/")

    with patch("requests.post", return_value=http_response) as post:
        response = client.withdraw("account", 1, 25.0)

    post.assert_called_once_with(
        "https://example.test/account/withdraw",
        json={"login": "account", "session": 1, "amount": 25.0},
        timeout=(3.0, 10.0),
    )
    http_response.raise_for_status.assert_called_once_with()
    assert response.code == OperationResponse.SUCCEED


def test_deposit_timeout_is_a_connection_error():
    client = ApiClient("https://example.test")

    with patch("requests.post", side_effect=requests.Timeout("read timed out")):
        response = client.deposit("account", 1, 10.0)

    assert response.code == OperationResponse.CONNECTION_ERROR
    assert response.body == "read timed out"
