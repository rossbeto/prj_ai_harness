"""System implementation of the IdGenerator port."""

import uuid


class UuidGenerator:
    def new_id(self) -> str:
        return uuid.uuid4().hex
