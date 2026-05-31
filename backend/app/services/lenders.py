from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories import LenderRepository
from app.schemas import LenderCreate
from app.seeds.lender_policies import get_seed_lenders


class LenderService:
    def __init__(self, db: Session):
        self.repository = LenderRepository(db)

    def list_lenders(self, active_only: bool = False):
        return self.repository.list(active_only=active_only)

    def get_lender(self, lender_id: str):
        lender = self.repository.get(lender_id)
        if lender is None:
            raise HTTPException(status_code=404, detail="Lender not found")
        return lender

    def create_lender(self, payload: LenderCreate):
        if self.repository.get_by_name(payload.name):
            raise HTTPException(status_code=409, detail="Lender name already exists")
        return self.repository.create(payload)

    def update_lender(self, lender_id: str, payload: LenderCreate):
        lender = self.get_lender(lender_id)
        return self.repository.replace(lender, payload)

    def delete_lender(self, lender_id: str) -> None:
        lender = self.get_lender(lender_id)
        self.repository.delete(lender)

    def seed_default_lenders(self) -> None:
        self.repository.seed_if_missing(get_seed_lenders())
