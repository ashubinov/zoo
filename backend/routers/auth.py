from fastapi import APIRouter, Depends, Response

from backend.dependencies import DB, Token, current_employee
from backend.repositories.session import revoke
from backend.schemas.employee import EmployeeOut, Login
from backend.services import auth

router = APIRouter(prefix="/api/auth", tags=["Сеанс"])


@router.post("/login", response_model=EmployeeOut)
async def login(data: Login, response: Response, db: DB, token: Token = None):
    employee, new_token = await auth.login(db, data, token)
    response.set_cookie("zoo_session", new_token, httponly=True, samesite="strict")
    return employee


@router.get("/me", response_model=EmployeeOut)
async def me(employee=Depends(current_employee)):
    return employee


@router.post("/logout", status_code=204)
async def logout(response: Response, db: DB, token: Token = None):
    if token:
        await revoke(db, token)
        await db.commit()
    response.delete_cookie("zoo_session", httponly=True, samesite="strict")
