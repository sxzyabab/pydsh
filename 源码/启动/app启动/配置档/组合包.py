'组合包层：补丁文件、包目录解析、层组合与跳过报告'
from __future__ import annotations
from collections.abc import Callable as 可调用
import os,copy,sys
from ....依赖.include import 应用插件补丁 as 应用条目补丁
from ....基础设施.通用工具 import 紧凑json编码
from ..异常 import 启动错误

__all__=['组合包补丁路径','解析组合包目录','组合条目','报告跳过组合包']

def 组合包补丁文件(组合包:object)->list:
    '字符串是一个文件，列表则按声明顺序'
    声明=组合包.get('patch') if isinstance(组合包,dict) else None
    文件表=[声明] if isinstance(声明,str) else 声明
    if not isinstance(文件表,list) or not all(isinstance(文件,str) for 文件 in 文件表):
        raise 启动错误('dsh.bundle.patch 必须是文件路径或文件路径列表')
    return 文件表

def 组合包补丁路径(包目录:str,组合包:object)->list:
    '按声明顺序解析成绝对路径'
    return [os.path.join(包目录,文件) for 文件 in 组合包补丁文件(组合包)]

def 从锚点解析包目录(锚点:str,包名:str)->str|None:
    '探测 node_modules 查找顺序'
    当前=os.path.dirname(锚点)
    while True:
        候选=os.path.join(当前,'node_modules',包名)
        if os.path.exists(os.path.join(候选,'package.json')):
            return 候选
        父=os.path.dirname(当前)
        if 父==当前:
            break
        当前=父
    return None

def 解析组合包目录(二进制名:str,包名:str,安装锚点:str,配置目录:str)->str:
    '安装锚点优先，然后是配置目录'
    for 锚点 in (安装锚点,os.path.join(配置目录,'package.json')):
        目录=从锚点解析包目录(锚点,包名)
        if 目录 is not None:
            return 目录
    raise 启动错误(
        二进制名+': 无法解析配置档组合包 '+紧凑json编码(包名)
        +"；若依赖未安装，请运行 'dsh plugin --profile "+os.path.basename(配置目录)+" install'"
    )

def 组合条目(各层:list,警告:可调用|None=None)->list:
    '在空根上把补丁层组合成有效条目列表'
    if 警告 is None:
        def 警告(消息:str):
            '没有警告接收方时丢掉组合警告'
            return None
    def 记警告(消息:str,*参数:object):
        '展开 %C'
        import re
        下标=[0]
        def 替(_:object)->str:
            '取下一参数'
            值=参数[下标[0]] if 下标[0]<len(参数) else None
            下标[0]=下标[0]+1
            return 紧凑json编码(值)
        警告(re.sub(r'%C',替,消息))
    展平=copy.deepcopy([补丁 for 补丁层 in 各层 for 补丁 in 补丁层])
    return 应用条目补丁([],展平,记警告)

def 报告跳过组合包(二进制名:str,配置:dict):
    '加载本身不打印；启动器每次启动调用一次'
    for 跳过项 in 配置.get('skippedBundles') or []:
        sys.stderr.write(二进制名+': skipping profile bundle '+紧凑json编码(跳过项['packageName'])+': '+跳过项['reason']+'\n')
