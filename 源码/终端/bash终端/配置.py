'本地 PTY 后端经过校验的配置'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ...依赖.schemastery import 字符串字段,数字字段,列表字段
from .异常 import 终端bash错误
from ...基础设施.通用工具 import 是否整值数

配置={
    'backendType':字符串字段(默认值='shell'),
    'shellPath':字符串字段(默认值='/bin/bash'),
    'shellArgs':列表字段(字符串字段(),默认值=['--noprofile','--norc','-i']),
    'rows':数字字段(默认值=40),
    'cols':数字字段(默认值=160),
    'scrollbackLines':数字字段(默认值=10000),
    'scrollbackMaxBytes':数字字段(默认值=4*1024*1024),
    'maxReadBytes':数字字段(默认值=256*1024),
    'pollIntervalMs':数字字段(默认值=50),
    'exactProbeAfterMs':数字字段(默认值=150),
    'idleSilenceMs':数字字段(默认值=3000),
    'handoffGraceMs':数字字段(默认值=500),
    'timeoutMs':数字字段(默认值=30000),
    'disposeGraceMs':数字字段(默认值=3000),
}

数值字段=(
    'rows','cols','scrollbackLines','scrollbackMaxBytes','maxReadBytes',
    'pollIntervalMs','exactProbeAfterMs','idleSilenceMs','handoffGraceMs','timeoutMs','disposeGraceMs',
)


@数据类(frozen=True)
class 本地终端配置:
    '校验后的本地 PTY 后端配置'
    后端类型:str
    命令解释器路径:str
    命令解释器参数:tuple
    行数:int
    列数:int
    回滚行数:int
    回滚最大字节:int
    最大读取字节:int
    轮询毫秒:int
    精确探测毫秒:int
    空闲静默毫秒:int
    交接宽限毫秒:int
    超时毫秒:int
    拆除宽限毫秒:int


def 校验配置(配置值:object)->本地终端配置:
    '每个数值字段都必须是正整数，且上下限能一起用。外部配置字典在这里收成对象'
    if type(配置值) is not dict:
        raise 终端bash错误('terminal-bash：配置必须是对象')
    if 'backendType' not in 配置值 or len(配置值['backendType'])==0:
        raise 终端bash错误('terminal-bash：backendType 不能是空的')
    if 'shellPath' not in 配置值 or len(配置值['shellPath'])==0:
        raise 终端bash错误('terminal-bash：shellPath 不能是空的')
    for 名称 in 数值字段:
        if 名称 not in 配置值:
            raise 终端bash错误(f'terminal-bash：{名称} 必须是正整数')
        字段值=配置值[名称]
        if not 是否整值数(字段值) or 字段值<=0:
            raise 终端bash错误(f'terminal-bash：{名称} 必须是正整数')
    if 配置值['maxReadBytes']>配置值['scrollbackMaxBytes']:
        raise 终端bash错误('terminal-bash：maxReadBytes 不能大于 scrollbackMaxBytes')
    if 配置值['handoffGraceMs']<配置值['pollIntervalMs']:#宽限里要能跑完一轮就绪轮询
        raise 终端bash错误('terminal-bash：handoffGraceMs 不能小于 pollIntervalMs，宽限里要能跑完一轮就绪轮询')
    参数=配置值['shellArgs'] if 'shellArgs' in 配置值 and 配置值['shellArgs'] is not None else ()
    return 本地终端配置(
        配置值['backendType'],
        配置值['shellPath'],
        tuple(参数),
        配置值['rows'],
        配置值['cols'],
        配置值['scrollbackLines'],
        配置值['scrollbackMaxBytes'],
        配置值['maxReadBytes'],
        配置值['pollIntervalMs'],
        配置值['exactProbeAfterMs'],
        配置值['idleSilenceMs'],
        配置值['handoffGraceMs'],
        配置值['timeoutMs'],
        配置值['disposeGraceMs'],
    )

__all__=['配置','校验配置','本地终端配置','终端bash错误']
