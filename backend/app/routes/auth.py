from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from app.database import connect
from app.security import hash_password, verify_password, create_token, decode_token
router=APIRouter(prefix='/auth',tags=['Authentication'])
bearer=HTTPBearer(auto_error=False)
class RegisterBody(BaseModel):
    name:str=Field(min_length=2,max_length=80)
    email:EmailStr
    password:str=Field(min_length=8,max_length=128)
class LoginBody(BaseModel):
    email:EmailStr
    password:str=Field(min_length=8,max_length=128)
def public_user(row): return {'id':row['id'],'name':row['name'],'email':row['email']}
def current_user(credentials:HTTPAuthorizationCredentials=Depends(bearer)):
    if not credentials: raise HTTPException(401,'Please log in to continue.')
    payload=decode_token(credentials.credentials)
    if not payload: raise HTTPException(401,'Your session has expired. Please log in again.')
    with connect() as con: row=con.execute('SELECT id,name,email FROM users WHERE id=?',(payload.get('sub'),)).fetchone()
    if not row: raise HTTPException(401,'Account not found.')
    return public_user(row)
@router.post('/register')
def register(body:RegisterBody):
    with connect() as con:
        if con.execute('SELECT id FROM users WHERE email=?',(body.email.lower(),)).fetchone(): raise HTTPException(409,'An account with this email already exists.')
        cur=con.execute('INSERT INTO users(name,email,password_hash) VALUES(?,?,?)',(body.name.strip(),body.email.lower(),hash_password(body.password)))
        row=con.execute('SELECT id,name,email FROM users WHERE id=?',(cur.lastrowid,)).fetchone()
    user=public_user(row); return {'access_token':create_token(user['id']),'token_type':'bearer','user':user}
@router.post('/login')
def login(body:LoginBody):
    with connect() as con: row=con.execute('SELECT * FROM users WHERE email=?',(body.email.lower(),)).fetchone()
    if not row or not verify_password(body.password,row['password_hash']): raise HTTPException(401,'Incorrect email or password.')
    user=public_user(row); return {'access_token':create_token(user['id']),'token_type':'bearer','user':user}
@router.get('/me')
def me(user=Depends(current_user)): return user
