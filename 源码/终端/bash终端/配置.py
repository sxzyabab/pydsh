'本地 PTY 后端经过校验的配置'
from ...依赖.schemastery import 字符串字段,数字字段,列表字段
from .异常 import 终端bash错误
from ...基础设施.通用工具 import 是否正安全整数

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

def 校验配置(配置值):
    '每个数值字段都必须是正的安全整数，且上下限能一起用。'
    if len(配置值['backendType'])==0:
        raise 终端bash错误('terminal-bash：backendType 不能是空的')
    if len(配置值['shellPath'])==0:
        raise 终端bash错误('terminal-bash：shellPath 不能是空的')
    for 名称 in 数值字段:
        字段值=配置值[名称]
        if not 是否正安全整数(字段值):
            raise 终端bash错误(f'terminal-bash：{名称} 必须是正整数')
    if 配置值['maxReadBytes']>配置值['scrollbackMaxBytes']:
        raise 终端bash错误('terminal-bash：maxReadBytes 不能大于 scrollbackMaxBytes')
    if 配置值['handoffGraceMs']<配置值['pollIntervalMs']:#宽限里要能跑完一轮就绪轮询
        raise 终端bash错误('terminal-bash：handoffGraceMs 不能小于 pollIntervalMs，宽限里要能跑完一轮就绪轮询')

__all__=['配置','校验配置','终端bash错误']
