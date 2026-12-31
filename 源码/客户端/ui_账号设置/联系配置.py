from __future__ import annotations
lazy import re
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator

__all__=['联系配置全局键','联系配置']

联系配置全局键='__DSH_CONTACT_CONFIG__'
默认问卷地址='https://trtgsjkv6r.feishu.cn/share/base/form/shrcnlCoGElW7MQznGy9r3YYXcg?hide_uid=1&hide_device_info=1&hide_harness_version=1'
问卷地址格式=re.compile(r'^https://[^/\s]+/')


class 联系配置(BaseModel):
    '问卷地址、来源与赠金确认的重试间隔。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    问卷地址:str=Field(默认问卷地址,alias='contactFormUrl',description='反馈问卷的 https 地址')
    来源:str=Field('',alias='contactSource',description='问卷里带的来源标记')
    重试间隔毫秒:float=Field(1000,alias='bonusAckRetryDelayMs',ge=1,description='赠金确认首次重试的间隔')
    重试上限毫秒:float=Field(60000,alias='bonusAckRetryMaxDelayMs',ge=1,description='赠金确认重试的间隔上限')

    @field_validator('问卷地址')
    @classmethod
    def 核对问卷地址(类,待验:str)->str:
        '问卷必须在 https 站点上，否则浏览器会拦'
        if 问卷地址格式.search(待验) is None:
            raise ValueError('contactFormUrl 必须是 https 网址')
        return 待验


class 联系配置工具:
    '问卷与赠金确认配置的校验'

    @staticmethod
    def 联系字段(原始:object=None)->dict:
        '校验问卷地址、来源和赠金确认重试间隔，交出浏览器侧认的字典'
        return 联系配置.model_validate({} if 原始 is None else 原始).model_dump(by_alias=True)
