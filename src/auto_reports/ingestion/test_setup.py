from pydantic import BaseModel


class Demo(BaseModel):
    name: str
    age: int


person = Demo(name="Minhaj", age=22)

print(person)
print(person.model_dump())