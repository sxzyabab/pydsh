'主目录是 Harness 用户数据根，默认 ~/.pydsh，环境变量 PYDSH_HOME。解析时若目录不存在就创建。智能体配置目录默认 ~/.agents，环境变量 DSH_AGENTS_HOME，与主目录互不覆盖'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
__all__=[#仅中文公开名
    '主目录名','默认主目录展示','主目录环境键','主目录路径工具',
    '智能体配置目录名','默认智能体配置展示','智能体配置环境键',
]

主目录名='.pydsh'
默认主目录展示='~/'+主目录名
主目录环境键='PYDSH_HOME'
智能体配置目录名='.agents'
默认智能体配置展示='~/'+智能体配置目录名
智能体配置环境键='DSH_AGENTS_HOME'

class 主目录路径工具:
    'Harness 主目录与智能体配置目录的解析、拼接与展示'

    @staticmethod
    def 规范化监视路径(路径:str)->str:
        """给原生文件系统监视器一份路径的规范拼写，即使最终分量尚不存在。
        最深的已存在祖先经 realpath 解析；后缀缺失时，还要证明该祖先是可枚举目录，再还原后缀。
        这防止 Windows 把普通文件祖先当成普通缺失，也防止短名别名与原生监视后端发出的长路径混用"""
        当前=os.path.abspath(路径)
        缺失分量=[]
        while True:
            try:
                规范=os.path.realpath(当前)
                if len(缺失分量)>0:
                    os.listdir(规范)
                缺失分量.reverse()
                return os.path.join(规范,*缺失分量) if len(缺失分量)>0 else 规范
            except OSError as 错误:
                if not isinstance(错误,FileNotFoundError):
                    raise 错误
                父路径=os.path.dirname(当前)
                if 父路径==当前:
                    raise 错误
                缺失分量.append(os.path.basename(当前))
                当前=父路径

    @staticmethod
    def 默认主目录()->str:
        '按平台路径规则解析默认 DeepSeek Harness 主目录'
        return os.path.join(os.path.expanduser('~'),主目录名)

    @staticmethod
    def 展开家目录路径(路径:str)->str:
        '把受支持的波浪号前缀展开为操作系统家目录'
        if 路径=='~':
            return os.path.expanduser('~')
        if 路径.startswith('~/') or 路径.startswith('~\\'):
            return os.path.join(os.path.expanduser('~'),路径[2:])
        return 路径

    @staticmethod
    def 解析根(显式路径:str|None,环境:object|None,环境键:str,回退:可调用)->str:
        '显式路径优先，然后非空白环境变量，最后回退。空白环境变量当作没设'
        if 环境 is None:
            环境=os.environ
        来自环境=环境.get(环境键)
        if 显式路径 is not None:
            选中=显式路径
        elif 来自环境 is not None and len(str(来自环境).strip())>0:
            选中=来自环境
        else:
            选中=回退()
        return os.path.abspath(主目录路径工具.展开家目录路径(选中))

    @staticmethod
    def 解析主目录(显式路径:str|None=None,环境:object|None=None)->str:
        'Harness 用户数据根。显式路径、PYDSH_HOME，然后 ~/.pydsh；不存在时创建'
        根=主目录路径工具.解析根(显式路径,环境,主目录环境键,主目录路径工具.默认主目录)
        if not os.path.exists(根):
            os.makedirs(根,exist_ok=True)
        return 根

    @staticmethod
    def 默认智能体配置目录()->str:
        '与别的智能体工具共用的配置根，默认 ~/.agents'
        return os.path.join(os.path.expanduser('~'),智能体配置目录名)

    @staticmethod
    def 解析智能体配置目录(显式路径:str|None=None,环境:object|None=None)->str:
        '显式路径、DSH_AGENTS_HOME，然后 ~/.agents。和 Harness 主目录互不覆盖'
        return 主目录路径工具.解析根(显式路径,环境,智能体配置环境键,主目录路径工具.默认智能体配置目录)

    @staticmethod
    def 根展示(解析后路径:str,默认路径:str,默认标签:str,环境键:str)->str:
        '等于默认根时用符号标签，否则用环境变量名。不返回本机绝对路径'
        if 解析后路径==os.path.abspath(默认路径):
            return 默认标签
        return '$'+环境键

    @staticmethod
    def 主目录路径(*分段:object)->str:
        '把路径分段拼到已解析的 DeepSeek Harness 主目录上；空列表返回主目录本身'
        return os.path.join(主目录路径工具.解析主目录(),*分段)

    @staticmethod
    def 缓存路径(选项或分段:str|dict|None=None,*分段:object)->str:
        """把路径分段拼到已解析 Harness 主目录的 缓存 目录上，不创建该目录；无参数则返回该目录本身。
        第一参可以是显式主目录覆盖 dict（键 dshHome）或第一段路径"""
        if 选项或分段 is None:
            return os.path.join(主目录路径工具.解析主目录(),'缓存',*分段)
        if isinstance(选项或分段,str):
            return 主目录路径工具.主目录路径('缓存',选项或分段,*分段)
        主目录覆盖=选项或分段['dshHome'] if 'dshHome' in 选项或分段 else None
        return os.path.join(主目录路径工具.解析主目录(主目录覆盖),'缓存',*分段)

    @staticmethod
    def 主目录展示(解析后的主目录:str)->str:
        '默认是 ~/.pydsh，其余是 $PYDSH_HOME'
        return 主目录路径工具.根展示(解析后的主目录,主目录路径工具.默认主目录(),默认主目录展示,主目录环境键)

    @staticmethod
    def 智能体配置展示(解析后的配置目录:str)->str:
        '默认是 ~/.agents，其余是 $DSH_AGENTS_HOME'
        return 主目录路径工具.根展示(解析后的配置目录,主目录路径工具.默认智能体配置目录(),默认智能体配置展示,智能体配置环境键)
