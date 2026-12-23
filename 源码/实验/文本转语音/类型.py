'''语音合成的提供方、可用性、快照与合成规格。线路键只出现在从原始与转字典。'''
from __future__ import annotations
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用

__all__=[
    '音频编码','不可用原因','码元数',
    '音频格式','合成提供方信息','可用性状态','合成提供方视图','合成快照',
    '合成输入','合成请求','合成规格','选择补丁','合成提供方','可用性来源',
]

音频编码='pcm-s16le'#所有提供方共用的流式编码
不可用原因='sign-in-required'#用户必须先登录，提供方才肯收文本

def 码元数(文本:str)->int:
    '按 UTF-16 码元计长度，一个辅助平面字符算两个；提供方的文本上限按码元声明'
    return len(文本.encode('utf-16-le'))//2


@数据类(frozen=True)
class 音频格式:
    '提供方输出的音频格式'
    编码:str
    采样率:int

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'encoding':自身.编码,'sampleRate':自身.采样率}


@数据类(frozen=True)
class 合成提供方信息:
    '合成器对外公开的事实'
    标识:str
    名称:str
    位置:str
    音频:音频格式
    最大码元:int
    音色:tuple

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'id':自身.标识,'name':自身.名称,'location':自身.位置,
            'audio':自身.音频.转字典(),'maxCharacters':自身.最大码元,
            'voices':list(自身.音色),
        }


@数据类(frozen=True)
class 可用性状态:
    '提供方此刻能不能合成'
    阶段:str
    原因:str|None=None
    消息:str|None=None

    @classmethod
    def 从原始(类,数据:dict)->可用性状态:
        '从线路字典读出可用性'
        return 类(
            数据['phase'],
            数据['reason'] if 'reason' in 数据 else None,
            数据['message'] if 'message' in 数据 else None,
        )

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'phase':自身.阶段}
        if 自身.原因 is not None:
            结果['reason']=自身.原因
        if 自身.消息 is not None:
            结果['message']=自身.消息
        return 结果


@数据类(frozen=True)
class 合成提供方视图:
    '提供方信息、可用性与生效音色'
    标识:str
    名称:str
    位置:str
    音频:音频格式
    最大码元:int
    音色:tuple
    可用性:可用性状态
    音色偏好:str

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'id':自身.标识,'name':自身.名称,'location':自身.位置,
            'audio':自身.音频.转字典(),'maxCharacters':自身.最大码元,
            'voices':list(自身.音色),'availability':自身.可用性.转字典(),
            'voice':自身.音色偏好,
        }


@数据类(frozen=True)
class 合成快照:
    '提供方名单与当前选中的提供方'
    提供方:tuple
    选中:str

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'providers':[一项.转字典() for 一项 in 自身.提供方],'selected':自身.选中}


@数据类(frozen=True)
class 合成输入:
    '一次合成的文本与音色'
    文本:str
    音色:str


@数据类(frozen=True)
class 合成请求:
    '调用方尚未套默认音色的合成请求'
    文本:str
    音色:str|None=None


@数据类(frozen=True)
class 合成规格:
    '已经钉死提供方的合成规格'
    提供方:object
    文本:str
    音色:str


@数据类(frozen=True)
class 选择补丁:
    '用户改过的音色'
    音色:str


class 可用性来源:
    '提供方的可用性探测'
    def __init__(自身,快照:可调用,订阅:可调用):
        '快照与订阅'
        自身.快照=快照
        自身.订阅=订阅


class 合成提供方:
    '一条已登记的合成器'
    def __init__(自身,信息:合成提供方信息,合成:可调用,可用性:可用性来源|None=None):
        '信息、合成入口与可选可用性'
        自身.信息=信息
        自身.合成=合成
        自身.可用性=可用性
