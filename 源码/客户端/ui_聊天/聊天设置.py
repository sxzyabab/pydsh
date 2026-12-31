from __future__ import annotations
lazy from typing import Literal
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=[
    '聊天设置命名空间','转录视图字段','折叠时机字段','折叠时机表','默认折叠时机',
    '转录视图模式表','遗留转录视图模式','遗留展开转录视图模式',
    '默认转录视图模式','性能用量模式表','默认性能用量','链接打开表','默认链接打开',
    '聊天设置配置',
]

聊天设置命名空间='ui-chat'
转录视图字段='transcriptView'
折叠时机字段='collapseTiming'
折叠时机表=('completion','next-input')
默认折叠时机='completion'
转录视图模式表=('compact','standard','detailed','verbose')
遗留转录视图模式='normal'
遗留展开转录视图模式='expanded'
默认转录视图模式='detailed'
性能用量模式表=('compact','detailed')
默认性能用量='detailed'
链接打开表=('sidebar','new-tab')
默认链接打开='sidebar'


class 聊天设置配置(BaseModel):
    '聊天展示偏好。遗留的转录视图取值归一成 detailed，其余未知取值原样留着'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    转录视图:str=Field(
        默认转录视图模式,alias=转录视图字段,description='工作步骤的展示档')
    折叠时机:Literal['completion','next-input']=Field(
        默认折叠时机,alias=折叠时机字段,description='完成的回合什么时候收回历史形态')
    折叠回复:Literal['all','final']=Field(
        'all',alias='foldedReplies',description='收起时保留哪些助手回复')
    性能用量:Literal['compact','detailed']=Field(
        默认性能用量,alias='performanceUsage',description='用量与统计的详细度')
    链接打开:Literal['sidebar','new-tab']=Field(
        默认链接打开,alias='linkOpening',description='普通点击 HTTP(S) 链接的去处')

    @field_validator('转录视图',mode='before')
    @classmethod
    def 归一遗留转录视图(类,待验:object)->object:
        '两份遗留取值读作 detailed。上游这一项是 loose 联合：认不出的取值也放过，由浏览器按默认档解释'
        if 待验 is None or 待验==遗留转录视图模式 or 待验==遗留展开转录视图模式:
            return 默认转录视图模式
        return 待验

    @field_validator('折叠时机',mode='before')
    @classmethod
    def 折叠时机缺席用默认(类,待验:object)->object:
        '缺席与 null 都按默认值读，与设置层的叠层语义一致'
        return 默认折叠时机 if 待验 is None else 待验

    @field_validator('折叠回复',mode='before')
    @classmethod
    def 折叠回复缺席用默认(类,待验:object)->object:
        '缺席与 null 都按默认值读'
        return 'all' if 待验 is None else 待验

    @field_validator('性能用量',mode='before')
    @classmethod
    def 性能用量缺席用默认(类,待验:object)->object:
        '缺席与 null 都按默认值读'
        return 默认性能用量 if 待验 is None else 待验

    @field_validator('链接打开',mode='before')
    @classmethod
    def 链接打开缺席用默认(类,待验:object)->object:
        '缺席与 null 都按默认值读'
        return 默认链接打开 if 待验 is None else 待验
