'网页服务器的部署配置：监听地址、端口、TLS 与 WSGI 中间件'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ipaddress import ip_address as 地址解析
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from .异常 import 网页服务器错误工具

__all__=['网页服务器配置','传输安全材料']


@数据类(frozen=True)
class 传输安全材料:
    '证书与私钥的文件路径'
    证书文件:str
    密钥文件:str

class 网页服务器配置(BaseModel):
    '监听地址、端口、TLS 与中间件。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True,arbitrary_types_allowed=True)
    主机:str=Field(alias='host',description='监听的具体 IP 字面量')
    端口:int=Field(alias='port',ge=0,le=65535,description='监听端口')
    传输安全:传输安全材料|None=Field(None,alias='tls',description='TLS 证书与私钥路径')
    中间件:object=Field(None,alias='中间件',description='包在桥外面的 WSGI 中间件工厂')

    @field_validator('主机')
    @classmethod
    def 核对主机(类,待验:str)->str:
        '主机必须是具体 IP 字面量，且不能是通配地址'
        地址=地址解析(待验) if isinstance(待验,str) else None
        if 地址 is None:
            网页服务器错误工具.拒绝非字面地址(待验)
        if 地址.is_unspecified:
            raise ValueError(f'网页服务器：主机 {待验!r} 是未指定地址，不能绑所有网卡')
        return 待验

    @field_validator('传输安全',mode='before')
    @classmethod
    def 核对传输安全(类,待验:object)->object:
        '配置里的 tls 是字典，收成材料对象'
        if isinstance(待验,传输安全材料) or 待验 is None:
            return 待验
        if not isinstance(待验,dict):
            raise ValueError('网页服务器：tls 必须是对象')
        if not isinstance(待验.get('certFile'),str):
            raise ValueError('网页服务器：缺少 tls.certFile')
        if not isinstance(待验.get('keyFile'),str):
            raise ValueError('网页服务器：缺少 tls.keyFile')
        return 传输安全材料(待验['certFile'],待验['keyFile'])

    @field_validator('中间件')
    @classmethod
    def 核对中间件(类,待验:object)->object:
        '给了就必须可调用'
        if 待验 is not None and callable(待验) is False:
            raise ValueError('网页服务器：中间件 必须是可调用对象')
        return 待验
