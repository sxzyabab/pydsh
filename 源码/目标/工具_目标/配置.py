'目标工具的部署配置：连续多少个目标轮次才允许标记阻塞'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['目标配置']

默认阻塞轮次=3#同一阻塞条件要连续这么多轮才允许 blocked


class 目标配置(BaseModel):
    '目标工具的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    阻塞轮次:int=Field(
        默认阻塞轮次,alias='blockedAfterConsecutiveRounds',ge=1,
        description='同一阻塞条件要连续经过这么多个目标轮次才允许标记 blocked',
    )
