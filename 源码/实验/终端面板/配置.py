'侧栏终端后端的等待阈值。静默时间必须能排得出等待原因'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...工具.超时 import 定时器延迟上限毫秒

__all__=['配置','校验配置','终端面板部署']

def 读取整数(数据:dict,字段名:str,缺省:int,最小:int,最大:int|None=None)->int:
    '缺省或越界在加载时拒绝'
    数值=缺省 if 字段名 not in 数据 or 数据[字段名] is None else 数据[字段名]
    if type(数值) is not int or 数值<最小 or (最大 is not None and 数值>最大):
        范围=str(最小)+' 到 '+str(最大) if 最大 is not None else str(最小)+' 及以上'
        raise ValueError(字段名+' 必须是 '+范围+' 的整数')
    return 数值

@数据类(frozen=True)
class 终端面板部署:
    '校验后的侧栏终端部署设置'
    后端类型:str
    列数:int
    行数:int
    首选壳:tuple
    环境:dict
    启动静默毫秒:int
    启动超时毫秒:int
    提示静默毫秒:int
    探测间隔毫秒:int
    空闲静默毫秒:int
    超时毫秒:int
    最大读字节:int
    读用户终端:bool

class 终端面板配置:
    '侧栏终端的尺寸、静默阈值，以及是否暴露用户自己的终端'

    def 校验数据(自身,数据:dict|None=None)->终端面板部署:
        '静默不能长过超时，否则文档里的等待原因不会出现'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise ValueError('terminal-panel 配置必须是对象')
        结果=终端面板部署(
            数据['backendType'] if 'backendType' in 数据 and isinstance(数据['backendType'],str) and len(数据['backendType'])>0 else 'shell',
            读取整数(数据,'cols',160,2,定时器延迟上限毫秒),
            读取整数(数据,'rows',40,1,定时器延迟上限毫秒),
            tuple(数据['preferredShells']) if 'preferredShells' in 数据 and isinstance(数据['preferredShells'],list) else (),
            数据['environment'] if 'environment' in 数据 and isinstance(数据['environment'],dict) else {'PAGER':'cat','GIT_PAGER':'cat'},
            读取整数(数据,'startupSilenceMs',300,1,定时器延迟上限毫秒),
            读取整数(数据,'startupTimeoutMs',15000,1,定时器延迟上限毫秒),
            读取整数(数据,'promptSilenceMs',300,1,定时器延迟上限毫秒),
            读取整数(数据,'probeIntervalMs',1000,1,定时器延迟上限毫秒),
            读取整数(数据,'idleSilenceMs',3000,1,定时器延迟上限毫秒),
            读取整数(数据,'timeoutMs',30000,1,定时器延迟上限毫秒),
            读取整数(数据,'maxReadBytes',256*1024,64),
            数据['readUserTerminals'] if 'readUserTerminals' in 数据 and type(数据['readUserTerminals']) is bool else True,
        )
        校验配置(结果)
        return 结果

def 校验配置(配置值:终端面板部署):
    '三个静默必须各自不大于它后面的截止'
    if 配置值.提示静默毫秒>配置值.空闲静默毫秒:
        raise ValueError('terminal-panel: promptSilenceMs must not exceed idleSilenceMs')
    if 配置值.空闲静默毫秒>配置值.超时毫秒:
        raise ValueError('terminal-panel: idleSilenceMs must not exceed timeoutMs')
    if 配置值.启动静默毫秒>配置值.启动超时毫秒:
        raise ValueError('terminal-panel: startupSilenceMs must not exceed startupTimeoutMs')

配置=终端面板配置()
