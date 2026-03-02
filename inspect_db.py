from sqlmodel import Session, select, create_engine
from backend.app.database import ChatMessage, DocumentRecord, SQLITE_URL

# Re-create engine (same as backend/app/database.py)
engine = create_engine(SQLITE_URL)

def print_messages():
    with Session(engine) as session:
        # Get all messages
        messages = session.exec(select(ChatMessage)).all()
        print(f"\n📚 Total Messages: {len(messages)}")
        for msg in messages:
            print(f"[{msg.timestamp}] {msg.role}: {msg.content[:50]}...")

def print_docs():
    with Session(engine) as session:
        # Get all documents
        docs = session.exec(select(DocumentRecord)).all()
        print(f"\n📄 Total Documents: {len(docs)}")
        for doc in docs:
            print(f"[{doc.upload_time}] {doc.filename}")

if __name__ == "__main__":
    print(f"Connecting to: {SQLITE_URL}")
    print_docs() 
    print_messages()
