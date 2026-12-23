'''创建工作树的请求、结果与相对路径约束。线协议键保持原文。

失败按调用方处置分开。码由工具边界从类型映射'''
from __future__ import annotations
from dataclasses import dataclass as 数据类

创建请求字段=('name','from')
创建结果字段=('path','branch','baseCommit','repositoryRoot')

@数据类(frozen=True)
class 工作树配置:
    '校验后的工作树服务配置'
    目录:str
    名称前缀:str
    git命令:str
    python命令:str
    超时毫秒:int
    宽限毫秒:int
    输出字节:int

@数据类(frozen=True)
class 创建规格:
    '一次创建用的分支名与起点修订'
    分支:str
    修订:str

@数据类(frozen=True)
class 命令结局:
    '一次受管命令的有界标准输出与退出码'
    标准输出:str
    退出码:int

@数据类(frozen=True)
class 创建结果:
    '一次成功检出。工具边界用 转字典 交出线协议键'
    路径:str
    分支:str
    基线提交:str
    仓库根:str

    def 转字典(自身)->dict:
        '还原成工具输出的驼峰字典'
        return {
            'path':自身.路径,
            'branch':自身.分支,
            'baseCommit':自身.基线提交,
            'repositoryRoot':自身.仓库根,
        }

class 工作树错误(Exception):
    '工作树失败的基类'
    def __init__(自身,消息:str):
        'message 给收尾拼接用。Python 异常本身不带这个属性'
        super().__init__(消息)
        自身.message=消息

class 工作树配置非法(工作树错误,ValueError):
    '配置、名称或修订不合法，改了才能过'

class 工作树已存在(工作树错误,FileExistsError):
    '分支或路径已经占住，这次创建不能覆盖'

class 工作树命令失败(工作树错误,OSError):
    'git 命令失败，或创建到一半停了'

class 工作树输出过大(工作树错误):
    '命令输出超过 maxOutputBytes，缩小范围或放弃这次读取'

class 工作树已拆除(工作树错误,RuntimeError):
    '服务已经拆除，不要再创建'

def 是相对路径(路径文本:object)->bool:
    '拒绝空串、反斜杠、冒号、空段、当前段与父段'
    if not isinstance(路径文本,str) or len(路径文本)==0:
        return False
    if '\\' in 路径文本 or ':' in 路径文本:
        return False
    for 段 in 路径文本.split('/'):
        if len(段)==0 or 段=='.' or 段=='..':
            return False
    return True
