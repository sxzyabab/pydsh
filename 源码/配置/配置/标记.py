'''pydantic 字段上的两个设置语义标记：密钥与易变。

标记是 Annotated 元数据里的实例，不是字符串键。写错名字在导入期就是 NameError；
标记类没有字段，写成 密钥('x') 或 易变(1) 在构造处就是 TypeError。
所以拼错、带参数都会当场报错，不会等到设置页或脱敏时才静默失效。
'''
from __future__ import annotations
lazy from dataclasses import dataclass
lazy from typing import Annotated,get_args,get_origin

__all__=['密钥','易变','标注工具','剥密钥','易变子字段']


@dataclass(frozen=True)
class 密钥:
    '标了这个字段是密钥：脱敏时剥掉，设置页按密码框渲染'


@dataclass(frozen=True)
class 易变:
    '标了这个字段运行中可更新：设置页的自动写入要跟着它'


标记类型=(密钥,易变)


class 标注工具:
    '从字段类型标注读取设置标记'

    @staticmethod
    def 字段标记(标注:object)->tuple:
        '从一个字段的类型标注里取出标记实例。非 Annotated 返回空'
        if get_origin(标注) is not Annotated:
            return ()
        参数=get_args(标注)
        return tuple(项 for 项 in 参数[1:] if isinstance(项,标记类型))

    @staticmethod
    def 是否易变(标注:object)->bool:
        '这个标注上标了易变'
        return any(isinstance(项,易变) for 项 in 标注工具.字段标记(标注))


def 剥密钥(标注:object)->object:
    '去掉标注上的密钥标记，留下其余部分。脱敏之后再校验用'
    if get_origin(标注) is not Annotated:
        return 标注
    参数=get_args(标注)
    留下=tuple(项 for 项 in 参数[1:] if not isinstance(项,密钥))
    if len(留下)==len(参数)-1:
        return 标注
    基类型=参数[0]
    return Annotated[基类型,*留下] if len(留下)>0 else 基类型


def 易变子字段(模型类:type)->tuple:
    '一个 pydantic 模型类里标了易变的字段名，按声明顺序'
    结果=[]
    for 字段名,字段信息 in 模型类.model_fields.items():
        if 标注工具.是否易变(字段信息.annotation):
            结果.append(字段名)
    return tuple(结果)
