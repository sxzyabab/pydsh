'窗口级键盘序列时序。宿主注入前校验，浏览器服务在读到页面全局时再校验一次'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['快捷键配置']

连续间隔上限=2147483646#浏览器侧计时器的毫秒上限


class 快捷键配置(BaseModel):
    '连续 Escape 之间的最大间隔。缺席取 500，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    停止序列毫秒:int=Field(
        500,alias='stopSequenceMs',ge=1,le=连续间隔上限,
        description='连按两次 Escape 算作停止的最大间隔')
