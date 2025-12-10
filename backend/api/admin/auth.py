"""Admin authentication endpoints."""

from fastapi import APIRouter, HTTPException, Request, Response, status

from api.deps import SettingsDep, AdminDep, RedisDep
from schemas.admin import AdminAuthRequest, AdminAuthResponse
from utils.auth import create_access_token, verify_password

router = APIRouter()

# Login-specific rate limit settings
LOGIN_RATE_LIMIT = 5  # Max attempts
LOGIN_RATE_WINDOW = 300  # 5 minutes

# Cookie settings
COOKIE_NAME = "admin_token"
COOKIE_MAX_AGE = 60 * 60 * 24  # 24 hours in seconds


@router.post("/auth", response_model=AdminAuthResponse)
async def admin_login(
    request: AdminAuthRequest,
    response: Response,
    settings: SettingsDep,
    http_request: Request,
    redis: RedisDep,
):
    """
    Authenticate admin user.

    Args:
        request: Login credentials
        response: HTTP response for setting cookies
        settings: Application settings
        http_request: HTTP request for IP extraction
        redis: Redis service for rate limiting

    Returns:
        JWT token for admin access (also set as httpOnly cookie)

    Raises:
        HTTPException: If credentials are invalid or rate limited
    """
    # Rate limit check for login attempts
    client_ip = http_request.client.host if http_request.client else "unknown"
    rate_limit_key = f"login_attempt:{client_ip}"

    is_allowed, remaining = await redis.check_rate_limit(
        identifier=rate_limit_key,
        limit=LOGIN_RATE_LIMIT,
        window=LOGIN_RATE_WINDOW,
    )

    if not is_allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Too many login attempts. Please try again in {LOGIN_RATE_WINDOW // 60} minutes.",
            headers={"Retry-After": str(LOGIN_RATE_WINDOW)},
        )

    # Validate credentials - username check and bcrypt password verification
    if (
        request.username != settings.admin_username
        or not verify_password(request.password, settings.admin_password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    # Create JWT token
    token = create_access_token(
        data={
            "sub": request.username,
            "is_admin": True,
        }
    )

    # Set httpOnly cookie for security (XSS protection)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=COOKIE_MAX_AGE,
        httponly=True,  # Prevent JavaScript access
        secure=not settings.debug,  # HTTPS only in production
        samesite="lax",  # CSRF protection
        path="/",
    )

    return AdminAuthResponse(token=token)


@router.post("/auth/logout")
async def logout(response: Response):
    """
    Logout admin user by clearing the auth cookie.

    Args:
        response: HTTP response for clearing cookies
    """
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        httponly=True,
        secure=True,
        samesite="lax",
    )
    return {"message": "Logged out successfully"}


@router.post("/auth/verify")
async def verify_token(
    admin: AdminDep,
):
    """
    Verify admin token validity.

    Args:
        admin: Admin payload from token (injected via dependency)

    Returns:
        Token validity status
    """
    return {"valid": True, "username": admin.get("sub")}


@router.get("/auth/me")
async def get_current_user(
    admin: AdminDep,
):
    """
    Get current admin user info.

    Args:
        admin: Admin payload from token (injected via dependency)

    Returns:
        User information
    """
    return {
        "id": admin.get("sub"),
        "username": admin.get("sub"),
        "role": "admin",
    }
