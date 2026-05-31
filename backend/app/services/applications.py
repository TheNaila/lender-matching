from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.repositories import ApplicationRepository
from app.schemas import ApplicationCreate


class ApplicationService:
    def __init__(self, db: Session):
        self.repository = ApplicationRepository(db)

    def list_applications(self):
        return self.repository.list()

    def get_application(self, application_id: str):
        application = self.repository.get(application_id)
        if application is None:
            raise HTTPException(status_code=404, detail="Application not found")
        return application

    def create_application(self, payload: ApplicationCreate):
        return self.repository.create(payload)

    def update_application(self, application_id: str, payload: ApplicationCreate):
        application = self.get_application(application_id)
        return self.repository.update(application, payload)

    def delete_application(self, application_id: str) -> None:
        application = self.get_application(application_id)
        self.repository.delete(application)
