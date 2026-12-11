from app.models import User
from app.repositories import SqlAlchemyRepositories
from app.schemas import ReservationCreate
from app.services import ReservationService


class ReservationPresenter:
    def __init__(self, repositories: SqlAlchemyRepositories):
        self.service = ReservationService(repositories)

    def create_reservation(self, data: ReservationCreate, customer: User):
        return self.service.create(data, customer)
