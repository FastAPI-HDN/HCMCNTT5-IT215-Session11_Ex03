from fastapi import FastAPI, Depends, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, Column, Integer, String, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel, Field
from typing import Literal
import datetime

DATABASE_URL = "mysql+pymysql://root:Dnam14012006!@localhost:3306/hospital_db"
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class MedicalDeviceModel(Base):
    __tablename__ = "medical_devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_code = Column(String(50), unique=True, nullable=False)
    device_name = Column(String(255), nullable=False)
    department = Column(String(100), nullable=False)
    status = Column(Enum('ACTIVE', 'INACTIVE'), default='ACTIVE', nullable=False)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class MedicalDeviceCreateSchema(BaseModel):
    device_code: str = Field(..., min_length=1)
    device_name: str = Field(..., min_length=3)
    department: str = Field(..., min_length=1)
    status: Literal['ACTIVE', 'INACTIVE'] = 'ACTIVE'

app = FastAPI(title="Medical Devices Management API")
Base.metadata.create_all(bind=engine)

def format_api_response(status_code: int, message: str, error: str = None, data: dict = None, path: str = "/"):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    }

@app.post("/devices", status_code=status.HTTP_201_CREATED)
def create_device(payload: MedicalDeviceCreateSchema, request: Request, db: Session = Depends(get_db)):
    try:
        existing_device = db.query(MedicalDeviceModel).filter(
            MedicalDeviceModel.device_code == payload.device_code
        ).first()

        if existing_device:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content=format_api_response(
                    status_code=400,
                    message="Device code already exists",
                    error="Bad Request",
                    path=request.url.path
                )
            )

        new_device = MedicalDeviceModel(
            device_code=payload.device_code,
            device_name=payload.device_name,
            department=payload.department,
            status=payload.status
        )
        db.add(new_device)
        db.commit()
        db.refresh(new_device)

        device_data = {
            "id": new_device.id,
            "device_code": new_device.device_code,
            "device_name": new_device.device_name,
            "department": new_device.department,
            "status": new_device.status
        }
        return format_api_response(
            status_code=201,
            message="Thêm thiết bị y tế thành công",
            data=device_data,
            path=request.url.path
        )

    except Exception:
        db.rollback()
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=format_api_response(
                status_code=500,
                message="Lỗi hệ thống khi xử lý lưu trữ dữ liệu",
                error="Internal Server Error",
                path=request.url.path
            )
        )

@app.get("/devices", status_code=status.HTTP_200_OK)
def get_all_devices(request: Request, db: Session = Depends(get_db)):
    devices = db.query(MedicalDeviceModel).all()
    
    list_devices = [
        {
            "id": device.id,
            "device_code": device.device_code,
            "device_name": device.device_name,
            "department": device.department,
            "status": device.status
        }
        for device in devices
    ]

    return format_api_response(
        status_code=200,
        message="Lấy danh sách thiết bị y tế thành công",
        data=list_devices,
        path=request.url.path
    )

@app.get("/devices/{device_id}", status_code=status.HTTP_200_OK)
def get_device_detail(device_id: int, request: Request, db: Session = Depends(get_db)):
    device = db.query(MedicalDeviceModel).filter(MedicalDeviceModel.id == device_id).first()
    
    if not device:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content=format_api_response(
                status_code=404,
                message="Device not found",
                error="Not Found",
                path=request.url.path
            )
        )

    device_data = {
        "id": device.id,
        "device_code": device.device_code,
        "device_name": device.device_name,
        "department": device.department,
        "status": device.status
    }
    return format_api_response(
        status_code=200,
        message="Lấy thông tin chi tiết thiết bị thành công",
        data=device_data,
        path=request.url.path
    )