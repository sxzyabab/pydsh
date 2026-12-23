'部署限额与可选壳剖面'
from __future__ import annotations
from ...依赖.schemastery import 字符串字段,列表字段,正整数字段,自然数字段

__all__=['配置模式']


class 配置模式:
    '部署限额与可选壳剖面'
    def __init__(自身):
        '准备字段校验器'
        自身.候选=列表字段(字符串字段(最小长度=1))
        自身.参数=列表字段(字符串字段())
        自身.文本=字符串字段()#路径与显示名
        自身.终端数=正整数字段()
        自身.列数=正整数字段(最小=2)
        自身.行数=正整数字段()
        自身.回滚=自然数字段()#可以为 0
        自身.缓冲=正整数字段(最小=1024)
        自身.输入=正整数字段()
        自身.宽限=正整数字段()
        自身.无人=自然数字段()#0 表示不回收
        自身.轮询=正整数字段()
        自身.重试=正整数字段()

    def 校验数据(自身,数据:dict|None=None)->dict:
        '缺省补上默认。非法则拒绝'
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('终端配置必须是对象')

        def 获取配置整数(字段:object,配置键:str,默认:int)->int:
            '缺键用默认，布尔不算整数'
            if 配置键 not in 数据 or 数据[配置键] is None:
                数值=默认
            else:
                数值=数据[配置键]
            if isinstance(数值,bool):
                raise TypeError('终端配置 '+配置键+' 必须是整数')
            字段.校验数据(数值)
            return 数值

        #省略 shell 则交给执行环境
        if 'shell' not in 数据 or 数据['shell'] is None:
            壳=None
        else:
            剖面=数据['shell']
            if not isinstance(剖面,dict):
                raise TypeError('终端配置 shell 必须是对象')
            自身.文本.校验数据(剖面['path'])
            自身.文本.校验数据(剖面['name'])
            if 'args' in 剖面 and 剖面['args'] is not None:
                自身.参数.校验数据(剖面['args'])
                参数=list(剖面['args'])
            else:
                参数=[]
            壳={'path':剖面['path'],'name':剖面['name'],'args':参数}
        #没给候选就用常见壳
        if 'shellCandidates' in 数据 and 数据['shellCandidates'] is not None:
            自身.候选.校验数据(数据['shellCandidates'])
            候选=list(数据['shellCandidates'])
        else:
            候选=['zsh','bash','fish','pwsh','powershell','cmd']#常见壳
        #整数限额。布尔不算整数，缺键用默认
        return {
            'shell':壳,
            'shellCandidates':候选,
            'maxTerminals':获取配置整数(自身.终端数,'maxTerminals',8),#每会话上限
            'maxCols':获取配置整数(自身.列数,'maxCols',500),
            'maxRows':获取配置整数(自身.行数,'maxRows',200),
            'scrollback':获取配置整数(自身.回滚,'scrollback',1000),
            'maxBufferedBytes':获取配置整数(自身.缓冲,'maxBufferedBytes',2*1024*1024),#跟随缓冲
            'maxInputBytes':获取配置整数(自身.输入,'maxInputBytes',64*1024),#单次输入
            'disposeGraceMs':获取配置整数(自身.宽限,'disposeGraceMs',1000),#终止宽限
            'unattendedTimeoutMs':获取配置整数(自身.无人,'unattendedTimeoutMs',7200000),
            'activityPollIntervalMs':获取配置整数(自身.轮询,'activityPollIntervalMs',30000),
            'cleanupRetryMs':获取配置整数(自身.重试,'cleanupRetryMs',60000),
        }
