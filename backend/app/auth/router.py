from fastapi import APIRouter, BackgroundTasks, Request, Response

from app.auth import repository as repo
from app.auth import schemas, service

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


@router.get("/session")
async def session(request: Request):
    return repo.public_user(await service.user_for(request))


@router.post("/register", status_code=201)
async def register(data: schemas.Register, request: Request, response: Response):
    return await service.sign_in(request, response, data, register=True)


@router.post("/login")
async def login(data: schemas.Login, request: Request, response: Response):
    return await service.sign_in(request, response, data)


@router.post("/logout", status_code=204)
async def logout(request: Request, response: Response):
    await repo.revoke_session(
        request.app.state.pool, service.digest(request.cookies.get(service.COOKIE, ""))
    )
    response.delete_cookie(service.COOKIE, path="/")
    response.delete_cookie("northside_guest", path="/")


@router.post("/verification-email", status_code=204)
async def resend(request: Request):
    user = await service.user_for(request)
    await service.throttle(request, "verification", user["email"])
    if not user["email_verified_at"]:
        await service.issue_email(request, user, "verify")


@router.post("/verify-email", status_code=204)
async def verify(data: schemas.Token, request: Request):
    await service.redeem(request, data.token, "verify")


@router.post("/forgot-password", status_code=202)
async def forgot(data: schemas.EmailInput, request: Request, background: BackgroundTasks):
    await service.throttle(request, "recovery", str(data.email))
    # Lookup and delivery both happen after the identical response for every address.
    background.add_task(service.recover_email, request, str(data.email))
    return {"status": "accepted"}


@router.post("/reset-password", status_code=204)
async def reset(data: schemas.Reset, request: Request, response: Response):
    await service.redeem(request, data.token, "reset", data.password)
    response.delete_cookie(service.COOKIE, path="/")
