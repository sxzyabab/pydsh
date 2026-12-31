'dsh plugin 与运行中装载服务共用的配置档包操作。配置档是一份可安装插件的工作目录'
from __future__ import annotations
lazy import os,re,json,tempfile,threading,subprocess
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....基础设施.通用工具 import 保留utf8尾部字节,截断utf8字节
lazy from ....工具.原子写入 import 原子替换工具
lazy from ....工具.线程调度 import 线程调度器
lazy from ....子进程.子进程 import 父环境工具
lazy from ...app启动.配置档.模块回退 import 配置档venv,venv模块目录,原生包目录
lazy from ...app启动.配置档.目录与清单 import 读取配置清单,写配置清单
lazy from ...app启动.配置档.已装组合包 import 写入配置组合包
lazy from ...app启动 import (
    解析组合包目录,
    加载覆盖补丁,
    读取组合包补丁声明,
)

__all__=[
    '组合包清单工具','保存清单',
    '注册表参数工具','清单字段工具','配置档解释器工具',
]

相对路径规格=re.compile(r'^(?P<prefix>(?:file|link):)?(?P<path>\.{1,2}(?:[/\\].*)?)$')

class 配置档解释器工具:
    '配置档 venv 里的解释器'
    @staticmethod
    def 配置档解释器(配置目录:str)->str:
        '配置档 venv 里的 python。没有 venv 时退回当前解释器'
        虚拟环境=配置档venv(配置目录)
        if os.name=='nt':
            候选=os.path.join(虚拟环境,'Scripts','python.exe')
        else:
            候选=os.path.join(虚拟环境,'bin','python')
        if os.path.isfile(候选):
            return 候选
        import sys
        return sys.executable

class 组合包清单工具:
    '组合包元数据读取'
    @staticmethod
    def 组合包清单(名称:str,目录:str,锚点:str)->dict|None:
        '按导入名读组合包元数据而不加载其代码；无组合包元数据则返回 None'
        包目录=解析组合包目录('pydsh',名称,锚点,目录)
        声明=读取组合包补丁声明(包目录,名称)
        if 声明 is None:
            return None
        return {'name':名称,'patch':声明}

def 保存清单(目录:str,清单:dict):
    '原子保存配置档清单并保留无关字段'
    写配置清单(目录,清单)

def 编码清单文本(清单)->str:
    '缩进两空格的 JSON 加换行'
    return json.dumps(清单,ensure_ascii=False,indent=2,allow_nan=False)+'\n'

class 清单字段工具:
    '清单上的字符串字段'
    @staticmethod
    def 读取字符串字段(清单:object,字段:str)->str|None:
        '清单上的字符串字段，有则返回'
        if isinstance(清单,dict):
            字段值=清单.get(字段)
        else:
            字段值=getattr(清单,字段,None)
        return 字段值 if isinstance(字段值,str) else None

class 子进程流工具:
    '子进程输出流的收集'
    @staticmethod
    def 收集流(字节流:object,种类:str,日志句柄:object,写出锁:object,状态:dict,选项:dict):
        '同步读子进程流并写入日志与有界输出'
        while True:
            块=字节流.read(4096)
            if not 块:
                break
            字节=块 if isinstance(块,(bytes,bytearray)) else 块.encode('utf-8')
            with 写出锁:
                日志句柄.write(字节)
                日志句柄.flush()
            回调=选项.get('onOutput')
            if 回调 is not None:
                回调(字节.decode('utf-8',errors='replace'),种类)
            with 写出锁:
                状态['output']=状态['output']+字节
                if len(状态['output'])>选项['outputBytes']:
                    #输出按字节累计，尾部截断必须落在字符边界
                    原文=状态['output'].decode('utf-8','ignore')
                    截断后=保留utf8尾部字节(原文,选项['outputBytes'])
                    状态['output']=截断后.encode('utf-8')

class 注册表参数工具:
    'pip 命令的索引源参数'
    @staticmethod
    def 注册表参数(注册表:str|None)->list:
        '把一次 pip 命令指向某索引源。None 表示用 pip 自己配置命名的那份'
        if 注册表 is None:
            return []
        return ['--index-url='+注册表]

