'''有界周期取回的部署配置。地址不带凭据与片段，间隔与上限在装载时校验'''
from __future__ import annotations
lazy from urllib.parse import urlsplit as 拆分URL,urlunsplit as 拼回URL
lazy from pydantic import BaseModel,ConfigDict,Field,field_validator
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from .异常 import 远程配置错误
__all__=['配置端点','取回策略']

配置端点='https://harness.deepseek.com/api/v0/config'#公开配置端点，部署可覆盖
间隔上限=定时器延迟上限毫秒*2//3#给最大正抖动留余量，等于 floor(定时器上限 / 1.5)
默认重试间隔=[120000,300000,600000,1200000,1800000]#失败退避，最后一项重复

class 取回策略(BaseModel):
    '有界周期取回的部署配置：端点、成功后间隔、失败退避、抖动、超时与响应上限'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    端点:str=Field(配置端点,alias='endpoint',description='配置端点，必须是不带凭据与片段的 HTTP(S) 地址')
    刷新间隔毫秒:int=Field(1200000,alias='refreshIntervalMs',ge=1,le=间隔上限,description='成功之后隔多久再取')
    重试间隔表:tuple[int,...]=Field(tuple(默认重试间隔),alias='retryIntervalsMs',min_length=1,description='失败退避表，最后一项重复')
    抖动比例:float=Field(0.1,alias='jitterRatio',ge=0,le=0.5,description='每次间隔按这个比例正负抖动')
    超时毫秒:int=Field(10000,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='整份响应的时限')
    响应字节上限:int=Field(65536,alias='maxResponseBytes',ge=1,le=1048576,description='解析前的响应字节上限')

    @field_validator('端点')
    @classmethod
    def 核对端点(类,待验:str)->str:
        '端点在这里规范化，控制器与请求只读规范写法'
        文本=待验
        if type(文本) is not str or len(文本)==0:
            raise 远程配置错误('远程配置端点必须是非空字符串')
        try:#拆分与取端口都会因畸形地址失败
            拆开=拆分URL(文本)
            端口=拆开.port
        except ValueError:
            raise 远程配置错误('远程配置端点必须是 HTTP(S) 地址，且不带凭据与片段') from None
        if 拆开.scheme not in ('http','https') or not 拆开.hostname:
            raise 远程配置错误('远程配置端点必须是 HTTP(S) 地址，且不带凭据与片段')
        if 拆开.username or 拆开.password or 拆开.fragment!='':
            raise 远程配置错误('远程配置端点必须是 HTTP(S) 地址，且不带凭据与片段')
        主机=拆开.hostname.lower()
        if ':' in 主机:#IPv6 字面量在地址里要带方括号
            主机='['+主机+']'
        默认端口=(拆开.scheme=='http' and 端口==80) or (拆开.scheme=='https' and 端口==443)
        if 端口 is not None and not 默认端口:
            主机=f'{主机}:{端口}'
        路径=拆开.path if len(拆开.path)>0 else '/'
        return 拼回URL((拆开.scheme,主机,路径,拆开.query,''))

    @field_validator('重试间隔表')
    @classmethod
    def 核对间隔表(类,待验:tuple)->tuple:
        '每一项都要装得进定时器'
        for 项 in 待验:
            if 项>间隔上限:
                raise ValueError(f'retryIntervalsMs 的每一项都必须在 1 到 {间隔上限} 之间')
        return 待验
