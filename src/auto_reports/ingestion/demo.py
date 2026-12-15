
from pydantic import BaseModel

class Student(BaseModel):
    name: str
    age: int
    email: str


student = Student(
    name="Minhaj",
    age=22,
    email="minhaj@example.com"
)

print(student)
print(student.name)
print(student.age)
