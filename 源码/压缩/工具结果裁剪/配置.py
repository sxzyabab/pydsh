'确定性工具结果修剪的配置'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field,model_validator

__all__=['修剪预算','修剪标记','默认预算']

修剪标记='\n\n[... tool result middle pruned ...]\n\n'


class 修剪预算(BaseModel):
    '一次修剪的码点预算。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    阈值:int=Field(8192,alias='thresholdChars',ge=1,description='超过这么多码点才修剪')
    开头:int=Field(4096,alias='headChars',ge=0,description='保留开头的码点数')
    结尾:int=Field(1024,alias='tailChars',ge=0,description='保留结尾的码点数')

    @model_validator(mode='after')
    def 核对预算(自身)->修剪预算:
        '头部、修剪标记与尾部保留的码点之和不能超过阈值'
        发出码点=自身.开头+len(修剪标记)+自身.结尾
        if 发出码点>自身.阈值:
            raise ValueError(
                f'headChars + marker + tailChars ({发出码点}) 不能超过 thresholdChars ({自身.阈值})')
        return 自身


默认预算=修剪预算()
