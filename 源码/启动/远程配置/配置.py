'''有界周期取回的部署配置。地址不带凭据与片段，间隔与上限在装载时校验'''
from __future__ import annotations
import math
from urllib.parse import urlsplit as 拆分URL,urlunsplit as 拼回URL
from ...工具.超时 import 定时器延迟上限毫秒
from .异常 import 远程配置错误
__all__=['配置端点','配置模式','配置']

配置端点='https://harness.deepseek.com/api/v0/config'#公开配置端点，部署可覆盖
间隔上限=定时器延迟上限毫秒*2//3#给最大正抖动留余量，等于 floor(定时器上限 / 1.5)
默认重试间隔=[120000,300000,600000,1200000,1800000]#失败退避，最后一项重复

def 规范化端点(文本:object)->str:
    '只接受不带凭据、不带片段的 HTTP(S) 地址；返回小写主机、补根路径的地址'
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

def 获取整数配置(配置值:dict,配置键名:str,默认值:int,最小取值:int,最大取值:int|None=None)->int:
    '缺省或 null 用默认；布尔、小数与越界都拒绝'
    if 配置键名 not in 配置值 or 配置值[配置键名] is None:
        取值=默认值
    else:
        取值=配置值[配置键名]
    if isinstance(取值,bool) or not isinstance(取值,int) or 取值<最小取值:
        raise 远程配置错误(f'远程配置 {配置键名} 必须是 {最小取值} 以上的整数')
    if 最大取值 is not None and 取值>最大取值:
        raise 远程配置错误(f'远程配置 {配置键名} 必须不超过 {最大取值}')
    return 取值

def 获取比例配置(配置值:dict,配置键名:str,默认值:float)->float:
    '缺省或 null 用默认；布尔与非有限数都拒绝，其余须落在 0 到 0.5'
    if 配置键名 not in 配置值 or 配置值[配置键名] is None:
        取值=默认值
    else:
        取值=配置值[配置键名]
    if isinstance(取值,bool) or not isinstance(取值,(int,float)):
        raise 远程配置错误(f'远程配置 {配置键名} 必须是 0 到 0.5 之间的数')
    if not math.isfinite(取值) or 取值<0 or 取值>0.5:
        raise 远程配置错误(f'远程配置 {配置键名} 必须是 0 到 0.5 之间的数')
    return 取值

def 获取间隔表(配置值:dict)->list:
    '失败退避表至少一项，每项都是 1 到上限之间的整数'
    if 'retryIntervalsMs' not in 配置值 or 配置值['retryIntervalsMs'] is None:
        return list(默认重试间隔)
    表=配置值['retryIntervalsMs']
    if type(表) is not list or len(表)==0:
        raise 远程配置错误('远程配置 retryIntervalsMs 必须是非空列表')
    结果=[]
    for 项 in 表:
        if isinstance(项,bool) or not isinstance(项,int) or 项<1 or 项>间隔上限:
            raise 远程配置错误(f'远程配置 retryIntervalsMs 的每一项都必须在 1 到 {间隔上限} 之间')
        结果.append(项)
    return 结果

class 配置模式:
    '有界周期取回的部署配置：端点、成功后间隔、失败退避、抖动、超时与响应上限'
    def 校验数据(自身,数据:dict|None=None)->dict:
        '缺省配置展开成完整字典；端点在这里规范化'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise 远程配置错误('远程配置必须是映射')
        if 'endpoint' not in 数据 or 数据['endpoint'] is None:
            端点=配置端点
        else:
            端点=规范化端点(数据['endpoint'])
        return {
            'endpoint':端点,
            'refreshIntervalMs':取整数(数据,'refreshIntervalMs',1200000,1,间隔上限),#20 分钟
            'retryIntervalsMs':获取间隔表(数据),
            'jitterRatio':取比例(数据,'jitterRatio',0.1),
            'timeoutMs':取整数(数据,'timeoutMs',10000,1,定时器延迟上限毫秒),#整份响应预算
            'maxResponseBytes':取整数(数据,'maxResponseBytes',65536,1,1048576),#解析前字节上限
        }

配置=配置模式()
