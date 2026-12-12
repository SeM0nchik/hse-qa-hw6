from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if auth_source is None or data_source is None:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password) if password else None
        if not login or encoded is None:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self._record_code(OperationResponse.ALREADY_INITIATED)
                return None
            return self._accept_account(login, self.call_register(login, encoded))

    def login(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password) if password else None
        if not login or encoded is None:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self._record_code(
                    OperationResponse.ALREADY_LOGGED, active_account.active_session
                )
                return None
            return self._accept_account(login, self.call_login(login, encoded))

    def _accept_account(
        self, login: str, response: OperationResponse
    ) -> Account | None:
        if response.code == OperationResponse.SUCCEED:
            if isinstance(response.body, Account):
                self.active_accounts[login] = response.body
                return response.body
            response = OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

        self.register_exception(OperationException(response))
        return None

    def _authorization_source(self) -> IAuthorizationSource:
        if self.server_auth_data is None:
            raise OperationException(
                OperationResponse(OperationResponse.CONNECTION_ERROR)
            )
        return self.server_auth_data

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().register(login, password)
        return self._account_response(
            login,
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.ALREADY_LOGGED,
                OperationResponse.ALREADY_INITIATED,
            ),
        )

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().login(login, password)
        return self._account_response(
            login,
            response,
            (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NO_USER_INCORRECT_PASSWORD,
                OperationResponse.ALREADY_LOGGED,
            ),
        )

    def _account_response(
        self, login: str, response: OperationResponse, accepted_codes: tuple[int, ...]
    ) -> OperationResponse:
        if response.code == OperationResponse.SUCCEED and type(response.body) is int:
            account = Account(login)
            account.active_session = response.body
            account.init_data_storage(self.server_accounts_data)
            return OperationResponse(OperationResponse.SUCCEED, account)
        if response.code in accepted_codes:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        session = account.get_active_session()
        if session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)

        response = self._authorization_source().logout(account.get_login(), session)
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if account is None or not account.get_login():
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return False

        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is None:
                self._record_code(OperationResponse.NOT_LOGGED)
                return False
            response = self.call_logout(active_account)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[login]
                return True

        self.register_exception(OperationException(response))
        return False

    def _record_code(self, code: int, body: object = None) -> None:
        self.register_exception(OperationException(OperationResponse(code, body)))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
