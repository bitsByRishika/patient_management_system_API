from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated, Literal, Optional
import json

#to run using uvicorn:- "uvicorn main:app --reload"
#to get the documentation use /docs in the url

app = FastAPI()
class Patient(BaseModel):
    ID : Annotated[str, Field(..., description='ID of the patient', examples=['P001'])]
    name : Annotated[str, Field(..., description='Name of the Patient')]
    age : Annotated[int, Field(..., gt=0, lt=120, description='Age of the patient')]
    sex : Annotated[Literal['Male', 'Female', 'Other'], Field(..., description='Gender of the patient')]
    height_m : Annotated[float, Field(..., gt=0, description='height of the patient in mts')]
    weight_kg : Annotated[float, Field(..., gt=0, description='weight of the patient in kgs')]
    location : Annotated[str, Field(..., description='city where the patient lives')]

    @computed_field
    @property
    def bmi(self)->float:
        bmi = round(self.weight_kg/(self.height_m**2), 2)
        return bmi
    
    @computed_field
    @property
    def verdict(self)->str:
        if self.bmi<18.5:
            return 'Underweight'
        elif self.bmi<25:
            return 'Normal'
        elif self.bmi<30:
            return 'Overweight'
        else:
            return 'Obese'

class PatientUpdate(BaseModel):
    ID : Annotated[Optional[str], Field(default=None)]
    name : Annotated[Optional[str], Field(default=None)]
    age : Annotated[Optional[int], Field(default=None, gt=0)]
    sex : Annotated[Optional[Literal['Male', 'Female', 'Other']], Field(default=None)]
    height_m : Annotated[Optional[float], Field(default=None, gt=0)]
    weight_kg : Annotated[Optional[float], Field(default=None, gt=0)]
    location : Annotated[Optional[str], Field(default=None)]

def load_data():
    with open('patients.json','r') as f:
        data = json.load(f)
    return data

def save_data(data):
    with open('patients.json','w') as f:
        json.dump(data, f)

@app.get('/')
def hello():
    return{'message' : 'Patient Management System API'}

@app.get('/about')
def about():
    return{'message' : 'A fully functional API to manage your Patients records.'}

@app.get('/view')
def view():
    data = load_data()
    return data

@app.get('/patient/{patient_id}')
#http://127.0.0.1:8000/docs
def view_patient(patient_id: str = Path(..., description = 'ID of Patient in the DB'), example = 'P001', ge=0):
    data = load_data()
    if patient_id in data:
        return data[patient_id]
    # return {'error':'Not Found!'} instean of this we will use custom status code
    raise HTTPException(status_code=404, detail="Data Not Found!")

@app.get('/sort')
#http://127.0.0.1:8000/sort?sort_by=bmi&order=desc
def sort_pateint(sort_by: str = Query(..., description = 'sort on the basis of height, weight, bmi'), order: str = Query('asc', description='Sort in ascending or descending order')):
    valid_fields = ['height', 'weight', 'bmi']
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Bad Request,invalid feild select from {valid_fields}')
    if order not in ['asc','desc']:
        raise HTTPException(status_code=400, detail='Invalid order, select between asc or desc')
    data = load_data()
    sort_order = True if order == 'desc' else False
    sorted_data = sorted(data.values(), key = lambda x: x.get(sort_by, 0), reverse = sort_order)

    return sorted_data

@app.post('/create')
def create_patient(patient: Patient):
    data = load_data()
    if patient.ID in data:  
        raise HTTPException(status_code=400, detail='Patient already exist')
    data[patient.ID] = patient.model_dump(exclude=['ID'])
    save_data(data)

    return JSONResponse(status_code=201, content={'message':'Patient creted successfully'})

@app.put('/edit/{patient_id}')
def update_patient(patient_id:str, patient_update:PatientUpdate):
    data = load_data()
    if patient_id not in data:
        raise HTTPException(status_code=404, detail='Patient not found')
    existing_patient_info = data[patient_id]
    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value
    
    existing_patient_info['ID'] = patient_id
    patient_pydantic_obj = Patient(**existing_patient_info) #converting to pydantic Patient model to recalculate bmi & verdict
    existing_patient_info = patient_pydantic_obj.model_dump(exclude=['ID'])
    data[patient_id] = existing_patient_info
    save_data(data)

    return JSONResponse(status_code=200, content={'message':'patient info updated'})

@app.delete('/delete/{patient_id}')
def delete_patient(patient_id):
    data = load_data()
    if patient_id not in data:
        raise HTTPException(status_code=404, detail='patient not found')
    del data[patient_id]
    save_data(data)
    return JSONResponse(status_code=200, content={'message':'patient info deleted'})