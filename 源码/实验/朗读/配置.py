'朗读的部署配置。两个值都在代价与请求数之间取舍：越短，提前停止时没播的付费音频越少，请求数越多'
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['配置','配置模式','分段秒下限','分段秒上限','调度秒下限','调度秒上限','朗读配置']

分段秒下限=5#一段的估算朗读秒数下限
分段秒上限=300#上限。一段太长，停止时废掉的音频太多
调度秒下限=1#界面提前来要下一段的剩余音频秒数下限
调度秒上限=300#上限


@数据类(frozen=True)
class 朗读配置:
    '校验后的分段秒与调度秒'
    分段秒:float
    调度秒:float


class 配置模式:
    '供加载器在启动前调用的配置校验。缺席的键按默认值补齐'
    def 校验数据(自身,数据:dict|None=None)->朗读配置:
        '补齐缺省，再逐项核对范围。布尔不是数字，一律拒绝'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise ValueError('朗读配置必须是对象')
        分段秒=30
        if 'segmentSeconds' in 数据 and 数据['segmentSeconds'] is not None:
            分段秒=数据['segmentSeconds']
        调度秒=15
        if 'dispatchBelowSeconds' in 数据 and 数据['dispatchBelowSeconds'] is not None:
            调度秒=数据['dispatchBelowSeconds']
        for 名,值 in (('segmentSeconds',分段秒),('dispatchBelowSeconds',调度秒)):
            if isinstance(值,bool) or not isinstance(值,(int,float)):
                raise ValueError(f'朗读的 {名} 必须是数字')
        if 分段秒<分段秒下限 or 分段秒>分段秒上限:
            raise ValueError('朗读的 segmentSeconds 必须在 5 到 300 之间')
        if 调度秒<调度秒下限 or 调度秒>调度秒上限:
            raise ValueError('朗读的 dispatchBelowSeconds 必须在 1 到 300 之间')
        return 朗读配置(分段秒,调度秒)


配置=配置模式()#加载器 Config
