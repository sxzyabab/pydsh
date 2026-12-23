'提供方拥有的请求重试政策配置与解析'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ....依赖.schemastery import (
    字符串字段,数字字段,整数字段,列表字段,复合类型字段,常量字段,
)
from ....工具.超时 import 定时器延迟上限毫秒
from ....基础设施.通用工具 import (
    是否整值数,是否有限数,是否正有限数,
)
from ..异常 import 空响应码,重试政策错误

__all__=(
    '重试政策错误','默认最大重试次数','默认初始延迟毫秒','默认最大延迟毫秒','默认抖动比例',
    '定时器延迟上限毫秒','默认可重试码','重试政策模式','重试政策工具',
    '普通重试政策','始终重试政策',
)

默认最大重试次数=5
默认初始延迟毫秒=500
默认最大延迟毫秒=10000
默认抖动比例=0.1
默认可重试码=(空响应码,'RATE_LIMIT','SERVER','TIMEOUT','TRANSPORT')
退避模式={
    'initialDelayMs':数字字段(最大=定时器延迟上限毫秒,默认值=默认初始延迟毫秒),
    'maxDelayMs':数字字段(最大=定时器延迟上限毫秒,默认值=默认最大延迟毫秒),
    'jitterRatio':数字字段(最小=0,最大=1,默认值=默认抖动比例),
}
普通政策模式={
    'mode':常量字段('normal',可空=False),
    'maxRetries':整数字段(最小=0,默认值=默认最大重试次数),
    'retryableCodes':列表字段(字符串字段(),默认值=list(默认可重试码)),
    'backoff':退避模式,
}
始终政策模式={
    'mode':常量字段('always',可空=False),
    'backoff':退避模式,
}
重试政策模式=复合类型字段(普通政策模式,始终政策模式)
普通政策键={'mode','maxRetries','retryableCodes','backoff'}
#切到 always 后，分层配置仍可能留着普通模式的字段；这些字段忽略，未知键仍拒绝
始终政策键={'mode','maxRetries','retryableCodes','backoff'}
退避键={'initialDelayMs','maxDelayMs','jitterRatio'}

class 重试政策工具:
    '提供方重试政策配置的校验与解析'
    @staticmethod
    def 校验键(配置对象:dict,允许:set,路径:str):
        '拒绝未知键'
        for 配置键 in 配置对象.keys():
            if 配置键 not in 允许:
                raise 重试政策错误(f'{路径}：未知键 "{配置键}"')

    @staticmethod
    def 解析退避(配置:dict|None,路径:str)->tuple:
        '解析并校验退避，返回三个数'
        if 配置 is not None:
            重试政策工具.校验键(配置,退避键,路径)
        if 配置 is None or 'initialDelayMs' not in 配置 or 配置['initialDelayMs'] is None:
            初始=默认初始延迟毫秒
        else:
            初始=配置['initialDelayMs']
        if 配置 is None or 'maxDelayMs' not in 配置 or 配置['maxDelayMs'] is None:
            最大=默认最大延迟毫秒
        else:
            最大=配置['maxDelayMs']
        if 配置 is None or 'jitterRatio' not in 配置 or 配置['jitterRatio'] is None:
            抖动=默认抖动比例
        else:
            抖动=配置['jitterRatio']
        if not 是否正有限数(初始) or 初始>定时器延迟上限毫秒:
            raise 重试政策错误(
                f'{路径}.initialDelayMs 必须是不大于 {定时器延迟上限毫秒} 的正有限数',
            )
        if not 是否正有限数(最大) or 最大>定时器延迟上限毫秒:
            raise 重试政策错误(
                f'{路径}.maxDelayMs 必须是不大于 {定时器延迟上限毫秒} 的正有限数',
            )
        if 初始>最大:
            raise 重试政策错误(f'{路径}.initialDelayMs 必须小于或等于 maxDelayMs')
        if not 是否有限数(抖动) or 抖动<0 or 抖动>1:
            raise 重试政策错误(f'{路径}.jitterRatio 必须在 0 到 1 之间')
        return 初始,最大,抖动

    @staticmethod
    def 解析重试政策(配置:dict|None,路径:str)->普通重试政策|始终重试政策:
        '校验、填默认，返回一份不可改的重试政策'
        #没给配置就用普通模式的默认次数、可重试码和退避
        if 配置 is None:
            初始,最大,抖动=重试政策工具.解析退避(None,f'{路径}.backoff')
            return 普通重试政策(默认最大重试次数,默认可重试码,初始,最大,抖动)
        模式值=配置['mode'] if 'mode' in 配置 else None
        #normal 校验次数和码列表，再冻成不可改政策
        if 模式值=='normal':
            重试政策工具.校验键(配置,普通政策键,路径)
            if 'maxRetries' not in 配置 or 配置['maxRetries'] is None:
                次数=默认最大重试次数
            else:
                次数=配置['maxRetries']
            if 'retryableCodes' not in 配置 or 配置['retryableCodes'] is None:
                可重试码=默认可重试码
            else:
                可重试码=配置['retryableCodes']
            if not 是否整值数(次数) or 次数<0:
                raise 重试政策错误(f'{路径}.maxRetries 必须是非负整数')
            if len(可重试码)==0:
                raise 重试政策错误(f'{路径}.retryableCodes 不能为空')
            for 错误码 in 可重试码:
                if not isinstance(错误码,str) or len(错误码)==0:
                    raise 重试政策错误(f'{路径}.retryableCodes 只能包含非空字符串')
            if len(set(可重试码))!=len(可重试码):
                raise 重试政策错误(f'{路径}.retryableCodes 不能有重复')
            退避=配置['backoff'] if 'backoff' in 配置 else None
            初始,最大,抖动=重试政策工具.解析退避(退避,f'{路径}.backoff')
            return 普通重试政策(次数,tuple(可重试码),初始,最大,抖动)
        #always 不看失败码，只校验退避
        if 模式值=='always':
            重试政策工具.校验键(配置,始终政策键,路径)
            退避=配置['backoff'] if 'backoff' in 配置 else None
            初始,最大,抖动=重试政策工具.解析退避(退避,f'{路径}.backoff')
            return 始终重试政策(初始,最大,抖动)
        raise 重试政策错误(f'{路径}.mode 必须是 "normal" 或 "always"')

@数据类(frozen=True)
class 普通重试政策:
    '命中失败码后，按次数和退避重试'
    最大重试次数:int
    可重试码:tuple
    初始延迟毫秒:float
    最大延迟毫秒:float
    抖动比例:float

    def 可重试(自身,失败码:str)->bool:
        '失败码是否在可重试码集合里'
        return 失败码 in 自身.可重试码

@数据类(frozen=True)
class 始终重试政策:
    '不看失败码，按退避继续'
    初始延迟毫秒:float
    最大延迟毫秒:float
    抖动比例:float

    def 可重试(自身,失败码:str)->bool:
        '始终政策不看失败码，任何失败都进入重试判断'
        return True
