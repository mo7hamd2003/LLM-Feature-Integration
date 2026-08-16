from src.routes import pr
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI()
# @app.exception_handler(RequestValidationError)
# async def validation_exception_handler(request: Request, exc: RequestValidationError):
#     """Global validation exception handler"""

#     errors = exc.errors()

#     error_details = [f"{err['loc'][-1]}: {err['msg']}" for err in errors]

#     return JSONResponse(
#         status_code=400,
#         content={"details": ", ".join(error_details)},
#     )
app.include_router(pr.router)
