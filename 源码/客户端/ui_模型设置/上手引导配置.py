'宿主和浏览器共用的页面引导选项'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['引导选项']


class 引导选项(BaseModel):
    '页面引导开关。缺省开启凭据引导，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    凭据引导:bool=Field(True,alias='credentialOnboarding',description='模型页是否展示凭据引导')
