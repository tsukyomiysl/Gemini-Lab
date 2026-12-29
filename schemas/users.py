from pydantic import BaseModel, field_validator, Field, ConfigDict
import uuid

class UserCreate(BaseModel):
    user_name : str = Field(min_length=3, max_length=20)
    user_password : str = Field(min_length=8, max_length=35)

    @field_validator("user_name", mode="before")
    @classmethod
    def validate_user_name(cls, value : str) -> str:
        if value and isinstance(value,str):
            cleaned_value = value.strip()
        else:
            raise ValueError("Incorrect type of username string")
        if len(cleaned_value) < 3:
            raise ValueError("user_name length cannot be less than 3")
        return cleaned_value

    @field_validator("user_password", mode="before")
    @classmethod
    def validate_password(cls, value : str) -> str:
        if value and isinstance(value, str):
            cleaned_value = value.strip()
            if not cleaned_value:
                raise ValueError("Password string cannot be empty")
            if len(value) < 8:
                raise ValueError("Password length cannot be less than 8")
        return value

class OutUser(BaseModel):
    model_config=ConfigDict(from_attributes=True)

    user_id : uuid.UUID
    user_name : str
    requests_count : int | None

class UserLogin(BaseModel):
    user_name : str
    user_password : str