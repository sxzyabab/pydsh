'一个 QQ 连接器机器人的平台选项。适配器配置的其余项保留默认值'
from __future__ import annotations
from pydantic import BaseModel,ConfigDict,Field,ValidationError
from .异常 import 即时通讯连接器qq错误

__all__=['机器人选项','解析选项']


class 机器人选项(BaseModel):
    'QQ 机器人选项。四项都是布尔，缺席取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    沙箱:bool=Field(False,alias='sandbox',description='是否用平台沙箱环境')
    标记文本:bool=Field(False,alias='markdown',description='是否启用 markdown')
    键盘:bool=Field(False,alias='keyboard',description='是否启用自定义键盘')
    流式:bool=Field(False,alias='stream',description='是否启用流式回复')


def 解析选项(选项:object)->dict:
    '补上默认值并校验；交出连接器认的字典'
    try:
        return 机器人选项.model_validate({} if 选项 is None else 选项).model_dump(by_alias=True)
    except ValidationError as 错误:
        raise 即时通讯连接器qq错误(f'QQ 机器人选项不合法：{错误}') from None
