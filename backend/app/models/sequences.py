from sqlalchemy import Sequence

from app.models.base import Base

pass_code_seq = Sequence("pass_code_seq", metadata=Base.metadata)
certificate_code_seq = Sequence("certificate_code_seq", metadata=Base.metadata)
receipt_code_seq = Sequence("receipt_code_seq", metadata=Base.metadata)
