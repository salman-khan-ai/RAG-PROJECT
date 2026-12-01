from app.utils.password import hash_password, verify_password
from app.models.user import User
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy import select



def create_user(name , email, password, session):

    hashed_password = hash_password(password)

    user = User(
        name  = name,
        email =  email,
        password_hash = hashed_password
    )

    try:
        session.add(user)
        session.commit()
        session.refresh(user)
        return user
    except IntegrityError:
        session.rollback()
        raise 



def authenticate_user(email, password, session: Session):
    
    statement = select(User).where(User.email == email)
    user = session.scalar(statement)
    
    
    if user is None:
        return None
 
    
    if not verify_password(password=password , password_hash=user.password_hash) :
        
        return None

    return {
        'id': user.id,
        'name': user.name,
        'email': user.email
    }

