'桌面上手引导写在宿主设置文档里的进度'
from __future__ import annotations
lazy from typing import Literal
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['桌面引导命名空间','上手引导进度','上手引导进度工具']

桌面引导命名空间='ui-settings-account'


class 上手引导进度(BaseModel):
    '设备本地的上手引导进度。没选过的项是 null'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    版本:Literal[1]=Field(1,alias='version',description='进度格式版本')
    步骤:Literal['welcome','credit','purpose','process','done']=Field(
        'welcome',alias='step',description='当前停在哪一步')
    目的:Literal['office','development','both']|None=Field(
        None,alias='purpose',description='用户选的用途，没选过是空')
    过程:Literal['compact','standard','detailed']|None=Field(
        None,alias='process',description='用户选的讲解详细度，没选过是空')
    完成:Literal['completed','skipped','api-key']|None=Field(
        None,alias='completion',description='怎么结束的，没结束是空')
    用量:Literal['compact','detailed']=Field('compact',alias='usage',description='用量展示的详细度')
    开发者工具:bool=Field(False,alias='developerTools',description='是否打开开发者工具')


class 上手引导进度工具:
    '上手引导进度的新建'

    @staticmethod
    def 新进度()->dict:
        '一次全新安装的进度'
        return 上手引导进度().model_dump(by_alias=True)
