'工作区预探索的插件配置与只读工具名单。配置文件缺失是正常状态，形状非法才失败'
from __future__ import annotations
from pydantic import BaseModel,ConfigDict,Field

配置文件相对路径='.pydsh/preexplore/会话初始探索.json'#相对会话工作目录，与 .pydsh/skills 同根
默认最大调用数=16#一次开场最多跑几条
默认最大总字节=32768#交给模型的总字节上限

#只收只读工具：写工具会撞审批，审批在开场没人应答，只会得到一条拒绝
只读工具名单=frozenset((
    'read','read_image','glob','grep','listdir','lsp','web_search','web_fetch',
))

__all__=['预探索配置','配置文件相对路径','只读工具名单','默认最大调用数','默认最大总字节']


class 预探索配置(BaseModel):
    '工作区预探索的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大调用数:int=Field(默认最大调用数,alias='maxCalls',ge=1,description='一次开场最多跑几条只读工具')
    最大总字节:int=Field(默认最大总字节,alias='maxBytes',ge=1,description='交给模型的结果总字节上限')
