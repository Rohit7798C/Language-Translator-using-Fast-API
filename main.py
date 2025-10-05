from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel
import json
import secrets
from passlib.context import CryptContext

app = FastAPI()
DB_FILE = "db.json"

class Item(BaseModel):
    id: int
    name: str
    description: str | None = None

def read_db():
    try:
        with open(DB_FILE, "r") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def write_db(data):
    with open(DB_FILE, "w") as f:
        json.dump(data, f, indent=2)

pwd_context = CryptContext(schemes = ["bcrypt"], deprecated = "auto")

security = HTTPBasic()

fake_users_db = {
    "john": pwd_context.hash("secret-password"),
    "jane": pwd_context.hash("pass2"),
}

def authenticate_user(credentials: HTTPBasicCredentials = Depends(security)):
    if credentials.username in fake_users_db:
        if pwd_context.verify(credentials.password, fake_users_db.get(credentials.username)):
            return credentials.username
    
    raise HTTPException(
        status_code = status.HTTP_401_UNAUTHORIZED,
        detail = "Incorrect username or password",
        headers = {"WWW-Authenticate" : "Basic"},
    )

@app.post("/items/", response_model=Item, status_code=201)
def create_item(item: Item, username: str = Depends(authenticate_user)):
    data = read_db()
    if any(i["id"] == item.id for i in data):
        raise HTTPException(status_code=400, detail="Item with this ID already exists.")
    data.append(item.dict())
    write_db(data)
    return item

@app.get("/items/", response_model=list[Item])
def read_all_items():
    return read_db()

@app.get("/items/{item_id}", response_model=Item)
def read_item(item_id: int):
    data = read_db()
    for item in data:
        if item["id"] == item_id:
            return item
    raise HTTPException(status_code=404, detail="Item not found")

@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, item: Item, username: str = Depends(authenticate_user)):
    data = read_db()
    for i, existing_item in enumerate(data):
        if existing_item["id"] == item_id:
            data[i] = item.dict()
            write_db(data)
            return item
    raise HTTPException(status_code=404, detail="Item not found")

@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int, username: str = Depends(authenticate_user)):
    data = read_db()
    new_data = [item for item in data if item["id"] != item_id]
    if len(new_data) == len(data):
        raise HTTPException(status_code=404, detail="Item not found")
    write_db(new_data)
    return {"message": "Item deleted successfully"}