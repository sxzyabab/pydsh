'''已校验的远程配置、本地保守默认值与只读快照。未知服务器字段一律忽略'''
from __future__ import annotations
lazy from .异常 import 远程配置版本不符,远程配置字段非法
__all__=['默认特性','快照工具','报文工具']

更新通道表=('stable','develop','nightly')#已知的更新通道推荐
默认特性={'auto_enable_experimental_plugins':False}#没有可用配置时采用的保守值

class 快照工具:
    '远程配置只读快照'
    @staticmethod
    def 构造快照(来源:str,配置:dict|None,特性:dict,最近成功时刻:int|None)->dict:
        '只读快照，键名沿用上游。来源是 default、cache 或 remote；配置为空表示仅默认，时刻是纪元毫秒。'
        return {
            'source':来源,
            'configuration':配置,
            'features':特性,
            'lastSuccessAt':最近成功时刻,
        }

class 报文工具:
    '远程配置报文校验'
    @staticmethod
    def 解析配置(报文值:object)->dict:
        '''校验一份解析后的报文；返回只含已知字段的配置。
        版本不对抛远程配置版本不符，其余字段不合规抛远程配置字段非法。'''
        if type(报文值) is not dict:
            raise 远程配置字段非法('远程配置报文必须是映射')
        版本=报文值['schema_version'] if 'schema_version' in 报文值 else None
        #1.0 与 1 在上游是同一个 number，YAML 可能给出浮点
        if isinstance(版本,bool) or not isinstance(版本,(int,float)) or 版本!=1:
            raise 远程配置版本不符('远程配置报文的 schema_version 必须是 1')
        修订=报文值['revision'] if 'revision' in 报文值 else None
        #上游按 UTF-16 码元限长，本仓库字符串预算统一按 UTF-8 字节
        if type(修订) is not str or len(修订)==0 or len(修订.encode('utf-8'))>256:
            raise 远程配置字段非法('远程配置报文的 revision 必须是 1 到 256 字节的字符串')
        特性=报文值['features'] if 'features' in 报文值 else None
        if type(特性) is not dict:
            raise 远程配置字段非法('远程配置报文的 features 必须是映射')
        #只留已知特性，其余服务器字段有意忽略
        已校验=dict(默认特性)
        if 'recommended_update_channel' in 特性:
            通道=特性['recommended_update_channel']
            if 通道 not in 更新通道表:
                raise 远程配置字段非法('远程配置的 recommended_update_channel 必须是 stable、develop 或 nightly')
            已校验['recommended_update_channel']=通道
        if 'auto_enable_experimental_plugins' in 特性:
            自动=特性['auto_enable_experimental_plugins']
            if type(自动) is not bool:
                raise 远程配置字段非法('远程配置的 auto_enable_experimental_plugins 必须是布尔值')
            已校验['auto_enable_experimental_plugins']=自动
        return {'schema_version':1,'revision':修订,'features':已校验}
