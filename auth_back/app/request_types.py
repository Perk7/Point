from pydantic import BaseModel, Field

class EmailRequest(BaseModel):
    """ Request body containing an email address """
    email: str = Field(..., description="Email address of the user")


class CodeRequest(BaseModel):
    """ Request body for submitting a verification code """

    email: str = Field(..., description="Email address the code was sent to")
    code: str = Field(..., description="Verification code (6 digits)")


class AccessTokenRequest(BaseModel):
    """ Request body that includes email used to verify tokens """

    email: str = Field(..., description="Email address of the user")

class RegistrationRequest(BaseModel):
    """ Request body for completing registration with nickname and email """

    nickname: str
    email: str