'配置档本身：目录名、模板、pyproject.toml 清单读写，以及随附配置的规范化'
from __future__ import annotations
lazy import os,re,tomllib
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from ....依赖.include import 同名配置路径
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....工具.主目录路径 import 主目录路径工具
lazy from ....工具.官方组合包 import (
    配置档模板表 as 配置模板,
    安装持有配置档元组 as 安装拥有元组,
    默认配置档组合包 as 默认组合包,
    可选组合包,
    退役组合包,
)#组合包名的唯一定义处在 工具.官方组合包
lazy from ..异常 import 启动错误

__all__=[#仅中文公开名
    '配置目录名','配置文件名','配置文件路径','配置补丁文件名','配置补丁路径','配置模板','默认组合包','可选组合包',
    '解析配置目录','初始化配置档','配置档清单','读取配置清单','写配置清单','规范化随附配置','丢掉退役组合包',
]

配置目录名='配置'
配置文件名='cordis.yml'#入口配置。同名 json 是 cordis.json
配置补丁文件名='cordis.patch.yml'#用户补丁。同名 json 是 cordis.patch.json
清单文件名='pyproject.toml'
组合包入口点组='pydsh.bundle'#分发声明补丁文件用这个 entry point 组
要求名形态=re.compile(r'^([A-Za-z0-9][A-Za-z0-9._-]*)\s*(.*)$',re.ASCII)

################################ 清单数据类 ################################

@数据类(frozen=True)
class 配置档清单:
    '一份配置档 pyproject.toml 的投影。依赖是包名到版本范围的映射，组合包有序'
    名称:str
    依赖:dict=字段(default_factory=dict)
    组合包:tuple=()
    私有:bool=True

    def 带组合包(自身,组合包:list)->配置档清单:
        '换一份组合包列表，其余字段不变'
        return 配置档清单(自身.名称,dict(自身.依赖),tuple(组合包),自身.私有)

    def 带依赖(自身,依赖:dict)->配置档清单:
        '换一份依赖表，其余字段不变'
        return 配置档清单(自身.名称,dict(依赖),自身.组合包,自身.私有)

    def 成文本(自身)->str:
        '写成 pyproject.toml 文本。只写本应用认的键，其余字段由人自行保留'
        行=['[project]','name = '+_引号(自身.名称),'version = "0.0.0"']
        if 自身.私有:
            行.append('private = true')
        if len(自身.依赖)>0:
            行.append('dependencies = [')
            for 包名,范围 in 自身.依赖.items():
                行.append('    '+_引号(包名+范围)+',')
            行.append(']')
        else:
            行.append('dependencies = []')
        行.append('')
        行.append('[tool.pydsh.profile]')
        if len(自身.组合包)>0:
            行.append('bundles = [')
            for 组合包名 in 自身.组合包:
                行.append('    '+_引号(组合包名)+',')
            行.append(']')
        else:
            行.append('bundles = []')
        return '\n'.join(行)+'\n'

################################ 配置树文件名 ################################

def 配置文件路径(目录:str)->str:
    '入口配置。cordis.yml 与 cordis.json 是同一个名字'
    return 同名配置路径(目录,配置文件名)

def 配置补丁路径(目录:str)->str:
    '用户补丁。cordis.patch.yml 与 cordis.patch.json 是同一个名字'
    return 同名配置路径(目录,配置补丁文件名)

配置补丁模板='''# Your patch layer for this dsh profile, applied after every bundle layer:
# a top-level YAML array of loader patch entries (id-targeted config
# overrides, disables, and insert lists; `!!js` expressions allowed).
[]
'''

def 解析配置目录(名:str,主目录:str|None=None)->str:
    '在 Harness 主目录下解析一个配置的目录'
    if 主目录 is None:
        主目录=主目录路径工具.解析主目录()
    if 名=='' or '/' in 名 or '\\' in 名 or 名 in ('.','..','node_modules','.venv'):
        raise 启动错误('dsh: 非法配置档名 '+紧凑json编码(名))
    return os.path.join(主目录,配置目录名,名)

################################ 清单读写 ################################

def _引号(文本:str)->str:
    'TOML 基本字符串，转义反斜杠与引号'
    return '"'+文本.replace('\\','\\\\').replace('"','\\"')+'"'

def 拆分要求(要求:str)->tuple:
    '把一条 PEP 508 依赖要求拆成 (包名, 版本范围)。范围可能为空串'
    匹配=要求名形态.match(要求.strip())
    if 匹配 is None:
        raise 启动错误('配置档依赖要求无法解析：'+紧凑json编码(要求))
    return 匹配.group(1),匹配.group(2).strip()

def 读取配置清单(二进制名:str,目录:str)->配置档清单:
    '读一份配置档的 pyproject.toml'
    路径=os.path.join(目录,清单文件名)
    try:
        文件=open(路径,'rb')
        try:
            原文=文件.read()
        finally:
            文件.close()
    except OSError as 错误:
        raise 启动错误(f'{二进制名}: 读取配置档清单失败: {错误}')
    try:
        解析=tomllib.loads(原文.decode('utf-8'))
    except (UnicodeDecodeError,tomllib.TOMLDecodeError) as 错误:
        raise 启动错误(二进制名+': 配置档清单不是合法 TOML：'+str(错误))
    项目=解析.get('project')
    if not isinstance(项目,dict):
        raise 启动错误(二进制名+': 配置档清单缺少 [project] 段')
    名称值=项目.get('name')
    if not isinstance(名称值,str) or 名称值.strip()=='':
        raise 启动错误(二进制名+': 配置档清单的 [project] name 必须是非空字符串')
    依赖={}
    要求表=项目.get('dependencies')
    if 要求表 is not None:
        if not isinstance(要求表,list):
            raise 启动错误(二进制名+': [project] dependencies 必须是数组')
        for 要求 in 要求表:
            if not isinstance(要求,str):
                raise 启动错误(二进制名+': [project] dependencies 的每一项必须是字符串')
            包名,范围=拆分要求(要求)
            依赖[包名]=范围
    工具段=解析.get('tool')
    配置段=工具段.get('pydsh') if isinstance(工具段,dict) else None
    配置档段=配置段.get('profile') if isinstance(配置段,dict) else None
    组合包值=配置档段.get('bundles') if isinstance(配置档段,dict) else None
    if 组合包值 is None:
        组合包=()
    elif not isinstance(组合包值,list) or not all(isinstance(项,str) for 项 in 组合包值):
        raise 启动错误(二进制名+': [tool.pydsh.profile] bundles 必须是字符串数组')
    else:
        组合包=tuple(组合包值)
    私有=项目.get('private') is True
    return 配置档清单(名称值,依赖,组合包,私有)

def 写配置清单(目录:str,清单:配置档清单):
    '把配置清单写回。原子替换，失败时原文件不变'
    from ....工具.原子写入 import 原子替换工具
    原子替换工具.原子写文件(os.path.join(目录,清单文件名),清单.成文本())

def 初始化配置档(目录:str,组合包列表:list):
    '初始化一个配置目录'
    os.makedirs(目录,exist_ok=True)
    清单路径=os.path.join(目录,清单文件名)
    if not os.path.exists(清单路径):
        清单=配置档清单('pydsh-profile-'+os.path.basename(目录),{},tuple(组合包列表),True)
        写配置清单(目录,清单)
    补丁路径=配置补丁路径(目录)#已有 yml 或同名 json 就不再建
    if not os.path.exists(补丁路径):
        文件=open(补丁路径,'w',encoding='utf-8')
        try:
            文件.write(配置补丁模板)
        finally:
            文件.close()

################################ 随附配置规范化 ################################

def 同组合包(左:list,右:list)->bool:
    '两个组合包列表是否同值同序'
    return list(左)==list(右)

def 丢掉退役组合包(目录:str,清单:配置档清单)->配置档清单:
    '清单列了退役组合包才写回'
    留下=[组合包名 for 组合包名 in 清单.组合包 if 组合包名 not in 退役组合包]
    if len(留下)==len(清单.组合包):
        return 清单
    规范化=清单.带组合包(留下)
    写配置清单(目录,规范化)
    return 规范化

def 规范化随附配置(名:str,目录:str,清单:配置档清单)->配置档清单:
    '把恰好是安装拥有的组合包元组规范化到其随附模板'
    拥有=安装拥有元组.get(名)
    当前=配置模板.get(名)
    if 当前 is None:
        return 清单
    是退役元组=拥有 is not None and 同组合包(清单.组合包,拥有)#旧安装元组
    if 是退役元组 is False:
        return 清单
    规范化=清单.带组合包(当前['bundles'])
    写配置清单(目录,规范化)
    return 规范化
