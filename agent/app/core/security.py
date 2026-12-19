from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings

_bearer = HTTPBearer(auto_error=False)


async def verify_agent_token(
    credentials: HTTPAuthorizationCredentials | None = Security(_bearer),
) -> None:
    """Every agent endpoint requires the shared secret.

    The agent binds to localhost, but a token is still required so that an
    arbitrary website open in the user's browser cannot call the local API.
    """
    settings = get_settings()
    if credentials is None or credentials.credentials != settings.agent_shared_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or missing agent token",
        )


RequireAuth = Depends(verify_agent_token)
