from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Depends, Form
from fastapi.responses import StreamingResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlmodel import Session, select
from backend.app.services.rag_service import rag_service
from backend.app.database import engine, ChatMessage, DocumentRecord, User, Conversation
from backend.app.core.security import get_password_hash, verify_password, create_access_token, decode_token
import shutil
import os
import json
import asyncio
from datetime import datetime
from typing import Optional, List

router = APIRouter()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/login")

# Hardcoded Admin Credentials
ADMIN_USER = "admin"
ADMIN_PASS = "admin123"

def get_session():
    with Session(engine) as session:
        yield session

def get_current_user(token: str = Depends(oauth2_scheme), session: Session = Depends(get_session)):
    payload = decode_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = session.get(User, payload.get("sub"))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user

class UserRegister(BaseModel):
    username: str
    password: str

class QueryRequest(BaseModel):
    question: str
    conversation_id: int

# Auth Endpoints
@router.post("/register")
def register(user_data: UserRegister, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.username == user_data.username)).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    
    if user_data.username.lower() == ADMIN_USER:
         raise HTTPException(status_code=400, detail="Reserved username")

    user = User(username=user_data.username, password_hash=get_password_hash(user_data.password))
    session.add(user)
    session.commit()
    return {"message": "User registered successfully"}

@router.post("/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = None
    
    # Special Admin Check
    if form_data.username == ADMIN_USER:
        # Check if admin exists in DB, if not create it
        admin_user = session.exec(select(User).where(User.username == ADMIN_USER)).first()
        if not admin_user:
            admin_user = User(
                username=ADMIN_USER, 
                password_hash=get_password_hash(ADMIN_PASS),
                is_admin=True
            )
            session.add(admin_user)
            session.commit()
            session.refresh(admin_user)
        
        if verify_password(form_data.password, admin_user.password_hash) or form_data.password == ADMIN_PASS:
             user = admin_user
    else:
        # Normal User Login
        user = session.exec(select(User).where(User.username == form_data.username)).first()
        if user and verify_password(form_data.password, user.password_hash):
             pass
        else:
             user = None

    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    access_token = create_access_token(data={"sub": str(user.id)})
    return {"access_token": access_token, "token_type": "bearer", "username": user.username, "is_admin": user.is_admin}

# Conversation Management
@router.post("/conversations")
def create_conversation(title: str = "New Chat", user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    conv = Conversation(user_id=user.id, title=title)
    session.add(conv)
    session.commit()
    session.refresh(conv)
    return conv

@router.get("/conversations")
def list_conversations(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    return session.exec(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.created_at.desc())).all()

@router.delete("/conversations/{conv_id}")
def delete_conversation(conv_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    conv = session.get(Conversation, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    session.delete(conv)
    session.commit()
    return {"status": "deleted"}

@router.get("/conversations/{conv_id}/history")
def get_conversation_history(conv_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    conv = session.get(Conversation, conv_id)
    if not conv:
        raise HTTPException(status_code=404)
    if conv.user_id != user.id and not user.is_admin:
         raise HTTPException(status_code=403)
         
    messages = session.exec(select(ChatMessage).where(ChatMessage.conversation_id == conv_id).order_by(ChatMessage.timestamp)).all()
    return messages
    
@router.post("/upload")
async def upload_file(
    conversation_id: int = Form(...),
    file: UploadFile = File(...), 
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session)
):
    """Upload a file to a specific conversation."""
    # Verify ownership
    conv = session.get(Conversation, conversation_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=403, detail="Invalid conversation")

    file_location = f"data/{conversation_id}_{file.filename}"
    
    try:
        # Save file locally
        os.makedirs(os.path.dirname(file_location), exist_ok=True)
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
        
        # Call RAG service to process file with CONVERSATION ISOLATION
        rag_service.add_document(file_location, conversation_id=conversation_id)
        
        # Save metadata to DB
        doc_record = DocumentRecord(conversation_id=conversation_id, filename=file.filename, upload_time=datetime.now())
        session.add(doc_record)
        session.commit()
        
        return {
            "filename": file.filename, 
            "status": "indexed", 
            "message": "File processed successfully"
        }
    except Exception as e:
        if os.path.exists(file_location):
            os.remove(file_location)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/conversations/{conv_id}/documents")
def get_conversation_documents(conv_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    conv = session.get(Conversation, conv_id)
    if not conv:
        raise HTTPException(status_code=404)
    if conv.user_id != user.id and not user.is_admin:
         raise HTTPException(status_code=403)
         
    docs = session.exec(select(DocumentRecord).where(DocumentRecord.conversation_id == conv_id)).all()
    return docs

@router.delete("/conversations/{conv_id}/documents/{doc_id}")
def delete_conversation_document(conv_id: int, doc_id: int, user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    conv = session.get(Conversation, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=403)

    doc = session.get(DocumentRecord, doc_id)
    if not doc or doc.conversation_id != conv_id:
        raise HTTPException(status_code=404)

    # Note: Removing from RAG index is complex if mixed in one collection. Metadata delete is supported by Chroma but LlamaIndex integration varies.
    # For now, we only delete from DB record.
    session.delete(doc)
    session.commit()
    return {"status": "deleted"}

@router.post("/query-stream")
async def query_stream_index(
    request: QueryRequest, 
    user: User = Depends(get_current_user),
    session: Session = Depends(get_session) # We need session to verify ownership internally if needed, or pass user
):
    """Ask a question and stream the answer."""
    # Verify conversation ownership
    with Session(engine) as check_session:
        conv = check_session.get(Conversation, request.conversation_id)
        if not conv or conv.user_id != user.id:
             raise HTTPException(status_code=403, detail="Access denied to this conversation")

        # Auto-Title: If first message, update title
        # Ensure we check the correct session
        if conv.title == "New Chat":
            conv.title = request.question[:30] + "..." if len(request.question) > 30 else request.question
            check_session.add(conv)
            check_session.commit()

    try:
        # Save User Message
        with Session(engine) as session_write:
            user_msg = ChatMessage(conversation_id=request.conversation_id, role="user", content=request.question, timestamp=datetime.now())
            session_write.add(user_msg)
            session_write.commit()

        # Get Engine for THIS conversation
        chat_engine = rag_service.get_chat_engine(conversation_id=request.conversation_id)
        streaming_response = chat_engine.stream_chat(request.question)
        
        async def event_generator():
            full_response_text = ""
            # Yield tokens
            for token in streaming_response.response_gen:
                if token:
                    full_response_text += token
                    data = json.dumps({"type": "token", "content": token})
                    yield f"data: {data}\n\n"
                    await asyncio.sleep(0.01)
            
            sources = []
            if hasattr(streaming_response, "source_nodes"):
                for node in streaming_response.source_nodes:
                    # Clean text
                    metadata = getattr(node.node, "metadata", {})
                    file_name = metadata.get("file_name", "Unknown File")
                    page_label = metadata.get("page_label", "N/A")
                    
                    # Clean source info for display (Filename + Page only)
                    source_entry = f"{file_name} (Page {page_label})"
                    sources.append(source_entry)
            
            # Save Assistant Message
            with Session(engine) as session_write:
                asst_msg = ChatMessage(conversation_id=request.conversation_id, role="assistant", content=full_response_text, timestamp=datetime.now())
                session_write.add(asst_msg)
                session_write.commit()

            data = json.dumps({"type": "sources", "content": sources})
            yield f"data: {data}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail=str(e))


# Admin Endpoints
@router.get("/admin/users")
def get_all_users(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return session.exec(select(User)).all()

@router.get("/admin/logs")
def get_all_logs(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    if not user.is_admin:
        raise HTTPException(status_code=403)
    return session.exec(select(ChatMessage).order_by(ChatMessage.timestamp.desc()).limit(100)).all()

