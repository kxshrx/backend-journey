from pydantic import BaseModel, Field, HttpUrl, ValidationError, field_validator


class Item(BaseModel):
    name: str = Field(min_length=1, max_length=20)
    price: int = Field(gt=0)
    url: HttpUrl | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, value: list[str]) -> list[str]:
        return sorted(t.strip().lower() for t in value if t.strip())


ok = Item(name="pen", price="10", tags=[" Python ", "api", "python"])
print(ok)
print(ok.model_dump())
print(ok.model_dump(exclude_unset=True))

try:
    Item(name="", price=1, url="nope")
except ValidationError as err:
    print("=====")
    for problem in err.errors():
        print(problem["loc"], problem["msg"])
        print("--------------")

print(Item.model_validate({"name": "x", "price": 2}).model_dump())
print(Item.model_validate({"name": "x", "price": 2}).price)


