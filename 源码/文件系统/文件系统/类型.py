'''文件系统的目标、元数据、写意图与结局。进程内只传这些对象，线路键只出现在从原始与转字典。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '身份工具','文件系统目标','文件元数据','路径元数据','目录子项','解析选项',
    '仅新建意图','按版本替换意图','写结局','编辑请求','编辑守卫','编辑结局',
    '存在观察载荷','缺失观察载荷','字节窗口',
]


class 身份工具:
    '把后端产出的原始字符串标成身份。只做标记，不校验也不转换'

    @staticmethod
    def 目标键(原始键:str)->str:
        '把后端给出的原始键标成目标键。消费方不制造它，只从解析结果收下'
        return 原始键

    @staticmethod
    def 版本令牌(原始版本:str)->str:
        '把后端给出的原始版本标成版本令牌。消费方不制造它，只从状态与结局收下'
        return 原始版本


@数据类(frozen=True)
class 文件系统目标:
    '后端解析出的稳定身份。目标键不透明，展示路径给人看'
    目标键:str
    展示路径:str

    @classmethod
    def 从原始(类,数据:dict)->文件系统目标:
        '线协议字典进本层只转这一次'
        return 类(数据['targetKey'],数据['displayPath'])

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'targetKey':自身.目标键,'displayPath':自身.展示路径}


@数据类(frozen=True)
class 文件元数据:
    '一次跟随链接的状态。不含内容'
    版本:str
    类型:str
    大小:int|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。没有大小时省略该键'
        结果={'version':自身.版本,'type':自身.类型}
        if 自身.大小 is not None:
            结果['size']=自身.大小
        return 结果


@数据类(frozen=True)
class 路径元数据:
    '不跟随末段链接的路径状态'
    版本:str
    类型:str
    大小:int|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。没有大小时省略该键'
        结果={'version':自身.版本,'type':自身.类型}
        if 自身.大小 is not None:
            结果['size']=自身.大小
        return 结果


@数据类(frozen=True)
class 目录子项:
    '目录的一个直接子项'
    名称:str
    类型:str
    目标:文件系统目标
    版本:str|None=None
    大小:int|None=None

    def 转字典(自身)->dict:
        '写成线协议字典。缺席的版本与大小省略'
        结果={'name':自身.名称,'type':自身.类型,'target':自身.目标.转字典()}
        if 自身.版本 is not None:
            结果['version']=自身.版本
        if 自身.大小 is not None:
            结果['size']=自身.大小
        return 结果


@数据类(frozen=True)
class 解析选项:
    '解析路径时的工作目录。缺席表示用后端默认'
    工作目录:str|None=None

    @classmethod
    def 从原始(类,数据:dict|None)->解析选项:
        '调用选项字典进本层只转这一次。None 表示没有选项'
        if 数据 is None:
            return 类()
        工作目录=None
        if 'cwd' in 数据 and 数据['cwd'] is not None:
            工作目录=数据['cwd']
        return 类(工作目录)


@数据类(frozen=True)
class 仅新建意图:
    '目标已存在则拒绝覆盖'


@数据类(frozen=True)
class 按版本替换意图:
    '按看到的版本替换。版本对不上报过期'
    版本:str


@数据类(frozen=True)
class 写结局:
    '一次整文件写入的结果。之前为 None 表示创建或没有基准文本'
    操作:str
    版本:str
    之前:str|None
    之后:str

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {
            'operation':自身.操作,
            'version':自身.版本,
            'before':自身.之前,
            'after':自身.之后,
        }


@数据类(frozen=True)
class 编辑请求:
    '一次字面量替换'
    旧串:str
    新串:str
    全部替换:bool

    @classmethod
    def 从原始(类,数据:dict)->编辑请求:
        '线协议字典进本层只转这一次'
        全部=False
        if 'replaceAll' in 数据:
            全部=数据['replaceAll']
        return 类(数据['oldString'],数据['newString'],全部)

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'oldString':自身.旧串,'newString':自身.新串,'replaceAll':自身.全部替换}


@数据类(frozen=True)
class 编辑守卫:
    '编辑前要比对的版本'
    版本:str


@数据类(frozen=True)
class 编辑结局:
    '一次字面量编辑的结果'
    版本:str
    之前:str
    之后:str

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'version':自身.版本,'before':自身.之前,'after':自身.之后}


@数据类(frozen=True)
class 存在观察载荷:
    '观察到目标在，并带上当时的版本'
    版本:str


@数据类(frozen=True)
class 缺失观察载荷:
    '观察到目标不在'


@数据类(frozen=True)
class 字节窗口:
    '从偏移起读的字节窗口'
    偏移:int
    长度:int

    @classmethod
    def 从原始(类,数据:dict)->字节窗口:
        '线协议字典进本层只转这一次'
        return 类(数据['offset'],数据['length'])
