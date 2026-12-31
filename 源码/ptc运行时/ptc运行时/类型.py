'''PTC 执行缝词汇：调用方交给运行时的输入与返回。进程内只传这些对象，线路键只出现在从原始与转字典。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 编程式工具调用运行时错误

__all__=[
    '绑定错误类','绑定命名空间','运行请求','运行规格',
    '运行沙箱','运行失败','运行结果','运行失败种类',
]

运行失败种类=(
    'exception','timeout','abort','worker-exit','invalid-output',
    'output-limit','protocol','sandbox-unavailable',
)#正交失败类


@数据类(frozen=True)
class 绑定错误类:
    '程序可见拒绝构造器'
    名称:str
    成员名属性:str

    @classmethod
    def 从原始(类,数据:object)->绑定错误类:
        '从线路字典读出错误类约定'
        if type(数据) is not dict:
            raise 编程式工具调用运行时错误('绑定错误类必须是对象')
        if 'name' not in 数据 or 'memberNameProperty' not in 数据:
            raise 编程式工具调用运行时错误('绑定错误类需要 name 与 memberNameProperty')
        return 类(数据['name'],数据['memberNameProperty'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'name':自身.名称,'memberNameProperty':自身.成员名属性}


@数据类(frozen=True)
class 绑定命名空间:
    '一组绑定函数'
    全局名:str
    函数表:tuple
    错误类:绑定错误类|None=None

    @classmethod
    def 从原始(类,数据:object)->绑定命名空间:
        '从线路字典读出命名空间。函数表按原对象收下'
        if type(数据) is not dict:
            raise 编程式工具调用运行时错误('绑定命名空间必须是对象')
        if 'global' not in 数据 or 'functions' not in 数据:
            raise 编程式工具调用运行时错误('绑定命名空间需要 global 与 functions')
        错误类=None
        if 'errorClass' in 数据 and 数据['errorClass'] is not None:
            错误类=绑定错误类.从原始(数据['errorClass'])
        函数表=数据['functions']
        if type(函数表) is dict:
            函数表=tuple(函数表.items())
        return 类(数据['global'],tuple(函数表),错误类)

    def 转字典(自身)->dict:
        '写成线路字典'
        结果={'global':自身.全局名,'functions':dict(自身.函数表)}
        if 自身.错误类 is not None:
            结果['errorClass']=自身.错误类.转字典()
        return 结果


@数据类(frozen=True)
class 运行请求:
    '一次程序输入'
    程序:str
    绑定:tuple
    工作目录:str|None=None
    超时毫秒:int|None=None
    沙箱政策:object=None
    丢弃完成值:bool=False
    状态主人:object=None

    @classmethod
    def 从原始(类,数据:object)->运行请求:
        '从线路字典读出请求'
        if type(数据) is not dict:
            raise 编程式工具调用运行时错误('运行请求必须是对象')
        if 'program' not in 数据 or 'bindings' not in 数据:
            raise 编程式工具调用运行时错误('运行请求需要 program 与 bindings')
        绑定=[]
        for 一项 in 数据['bindings']:
            绑定.append(绑定命名空间.从原始(一项))
        工作目录=数据['cwd'] if 'cwd' in 数据 else None
        超时毫秒=数据['timeoutMs'] if 'timeoutMs' in 数据 else None
        沙箱政策=数据['sandboxPolicy'] if 'sandboxPolicy' in 数据 else None
        丢弃=False
        if 'discardCompletion' in 数据 and 数据['discardCompletion'] is True:
            丢弃=True
        状态主人=数据['stateOwner'] if 'stateOwner' in 数据 else None
        return 类(数据['program'],tuple(绑定),工作目录,超时毫秒,沙箱政策,丢弃,状态主人)


@数据类(frozen=True)
class 运行规格:
    '已解析输入。工作目录与超时毫秒必填，超时可为 None 表示不设截止'
    程序:str
    绑定:tuple
    工作目录:str
    超时毫秒:int|None
    沙箱政策:object=None
    丢弃完成值:bool=False
    状态主人:object=None

    @classmethod
    def 从原始(类,数据:object)->运行规格:
        '从线路字典读出规格'
        请求=运行请求.从原始(数据)
        if 请求.工作目录 is None:
            raise 编程式工具调用运行时错误('运行规格需要 cwd')
        if 'timeoutMs' not in 数据:
            raise 编程式工具调用运行时错误('运行规格需要 timeoutMs')
        return 类(
            请求.程序,请求.绑定,请求.工作目录,请求.超时毫秒,
            请求.沙箱政策,请求.丢弃完成值,请求.状态主人,
        )


@数据类(frozen=True)
class 运行沙箱:
    '文件围栏事实'
    模式:str
    已拒绝:bool
    执行力度:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典。没有执行力度时省略该键'
        结果={'mode':自身.模式,'denied':自身.已拒绝}
        if 自身.执行力度 is not None:
            结果['enforcement']=自身.执行力度
        return 结果


@数据类(frozen=True)
class 运行失败:
    '失败类与细节'
    种类:str
    消息:str

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'kind':自身.种类,'message':自身.消息}


@数据类(frozen=True)
class 运行结果:
    '一次运行结局。失败写在错误字段上，不靠抛出来报告程序失败'
    输出:tuple
    沙箱:运行沙箱|None=None
    值:object=None
    输出已截断:bool=False
    错误:运行失败|None=None

    def 转字典(自身)->dict:
        '写成线路字典。缺席的可选字段省略'
        结果={'output':list(自身.输出)}
        if 自身.沙箱 is not None:
            结果['sandbox']=自身.沙箱.转字典()
        if 自身.值 is not None:
            结果['value']=自身.值
        if 自身.输出已截断 is True:
            结果['outputTruncated']=True
        if 自身.错误 is not None:
            结果['error']=自身.错误.转字典()
        return 结果
