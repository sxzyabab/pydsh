'朗读的部署配置。两个值都在代价与请求数之间取舍：越短，提前停止时没播的付费音频越少，请求数越多'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=['朗读配置','分段秒下限','分段秒上限','调度秒下限','调度秒上限']

分段秒下限=5#一段的估算朗读秒数下限
分段秒上限=300#上限。一段太长，停止时废掉的音频太多
调度秒下限=1#界面提前来要下一段的剩余音频秒数下限
调度秒上限=300#上限

class 朗读配置(BaseModel):
    '加载器在启动前校验的部署配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    分段秒:float=Field(
        30,alias='segmentSeconds',ge=分段秒下限,le=分段秒上限,
        description='一段的估算朗读秒数',
    )
    调度秒:float=Field(
        15,alias='dispatchBelowSeconds',ge=调度秒下限,le=调度秒上限,
        description='剩余音频低于这么多秒时界面来要下一段',
    )

    @field_validator('分段秒','调度秒',mode='before')
    @classmethod
    def 只认数字(类,待验:object)->object:
        'bool 是 int 的子类，字符串也不该被悄悄转成数字'
        if isinstance(待验,bool) or not isinstance(待验,(int,float)):
            raise ValueError('必须是数字')
        return 待验
