from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas import (
    ApplicationCreate,
    ApplicationRead,
    ApplicationUpdate,
    LenderCreate,
    LenderRead,
    LenderUpdate,
    MatchResultRead,
    UnderwritingRunCreate,
    UnderwritingRunRead,
)
from app.services.applications import ApplicationService
from app.services.lenders import LenderService
from app.services.underwriting import UnderwritingService

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/applications", response_model=ApplicationRead, status_code=status.HTTP_201_CREATED)
def create_application(payload: ApplicationCreate, db: Session = Depends(get_db)):
    return ApplicationService(db).create_application(payload)


@router.get("/applications", response_model=list[ApplicationRead])
def list_applications(db: Session = Depends(get_db)):
    return ApplicationService(db).list_applications()


@router.get("/applications/{application_id}", response_model=ApplicationRead)
def get_application(application_id: str, db: Session = Depends(get_db)):
    return ApplicationService(db).get_application(application_id)


@router.put("/applications/{application_id}", response_model=ApplicationRead)
def update_application(
    application_id: str, payload: ApplicationUpdate, db: Session = Depends(get_db)
):
    return ApplicationService(db).update_application(application_id, payload)


@router.delete("/applications/{application_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_application(application_id: str, db: Session = Depends(get_db)):
    ApplicationService(db).delete_application(application_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/lenders", response_model=LenderRead, status_code=status.HTTP_201_CREATED)
def create_lender(payload: LenderCreate, db: Session = Depends(get_db)):
    return LenderService(db).create_lender(payload)


@router.get("/lenders", response_model=list[LenderRead])
def list_lenders(db: Session = Depends(get_db)):
    return LenderService(db).list_lenders()


@router.get("/lenders/{lender_id}", response_model=LenderRead)
def get_lender(lender_id: str, db: Session = Depends(get_db)):
    return LenderService(db).get_lender(lender_id)


@router.put("/lenders/{lender_id}", response_model=LenderRead)
def update_lender(lender_id: str, payload: LenderUpdate, db: Session = Depends(get_db)):
    return LenderService(db).update_lender(lender_id, payload)


@router.delete("/lenders/{lender_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lender(lender_id: str, db: Session = Depends(get_db)):
    LenderService(db).delete_lender(lender_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/underwriting-runs", response_model=UnderwritingRunRead, status_code=status.HTTP_201_CREATED)
def create_underwriting_run(payload: UnderwritingRunCreate, db: Session = Depends(get_db)):
    return UnderwritingService(db).initiate_run(payload.application_id)


@router.get("/underwriting-runs/{run_id}", response_model=UnderwritingRunRead)
def get_underwriting_run(run_id: str, db: Session = Depends(get_db)):
    return UnderwritingService(db).get_run(run_id)


@router.get("/underwriting-runs/{run_id}/results", response_model=list[MatchResultRead])
def get_underwriting_results(run_id: str, db: Session = Depends(get_db)):
    return UnderwritingService(db).get_run(run_id).match_results
