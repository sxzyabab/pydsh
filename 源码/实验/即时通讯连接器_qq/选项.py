'一个 QQ 连接器机器人的平台选项。适配器配置的其余项保留默认值'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['机器人选项']


class 机器人选项(BaseModel):
    'QQ 机器人选项。四项都是布尔，缺席取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    沙箱:bool=Field(False,alias='sandbox',description='是否用平台沙箱环境')
    标记文本:bool=Field(False,alias='markdown',description='是否启用 markdown')
    键盘:bool=Field(False,alias='keyboard',description='是否启用自定义键盘')
    流式:bool=Field(False,alias='stream',description='是否启用流式回复')

