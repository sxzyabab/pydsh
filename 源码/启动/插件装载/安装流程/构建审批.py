'批准当前配置档工作区设置里 pnpm 待决的依赖脚本'
from __future__ import annotations
import os,re
import yaml
from ....工具.原子写入 import 原子替换工具
from ..异常 import 装载失败,注册表错误

__all__=['记下待决构建','批准构建']

待决占位='set this to true or false'#pnpm 11 待决标量
忽略构建=re.compile(r'\bIgnored build scripts: (.+)')#非交互运行点名跳过的脚本

def 判定含锚点或别名(节点:object)->bool:
    'allowBuilds 子树是否含 YAML 锚点或别名'
    if 节点 is None:
        return False
    if getattr(节点,'anchor',None):
        return True
    if isinstance(节点,yaml.nodes.AliasNode):
        return True
    if isinstance(节点,yaml.nodes.CollectionNode):
        for 节点项 in 节点.value:
            if isinstance(节点项,tuple):
                for 子节点 in 节点项:
                    if 判定含锚点或别名(子节点):
                        return True
            elif 判定含锚点或别名(节点项):
                return True
    return False

def 读取策略(目录:str)->dict:
    '读出 pnpm-workspace.yaml 的文档与待决包名；锚点/别名拒绝'
    #文件不在或 ENOENT 当成空映射，其它读错误照常抛
    路径=os.path.join(目录,'pnpm-workspace.yaml')
    try:
        文件=open(路径,'r',encoding='utf-8')
        try:
            文本=文件.read()
        finally:
            文件.close()
    except FileNotFoundError:
        文本='{}\n'
    except OSError as 错误:
        if getattr(错误,'errno',None)!=2:
            raise
        文本='{}\n'
    #文档必须是映射；allowBuilds 也必须是映射，且不能有锚点或别名
    根=yaml.compose(文本)
    if 根 is None:
        根=yaml.compose('{}\n')
    if not isinstance(根,yaml.nodes.MappingNode):
        raise 注册表错误('pnpm-workspace.yaml 必须是 YAML 映射')
    构建节点=None
    for 键节点,值节点 in 根.value:
        if isinstance(键节点,yaml.nodes.ScalarNode) and 键节点.value=='allowBuilds':
            构建节点=值节点
            break
    if 构建节点 is not None and not isinstance(构建节点,yaml.nodes.MappingNode):
        raise 注册表错误('allowBuilds 必须是 YAML 映射')
    if 判定含锚点或别名(构建节点):
        raise 注册表错误('allowBuilds 不得含 YAML 锚点或别名')
    文档=yaml.safe_load(文本)
    if 文档 is None:
        文档={}
    if not isinstance(文档,dict):
        raise 注册表错误('pnpm-workspace.yaml 必须是 YAML 映射')
    构建=文档.get('allowBuilds')
    if 构建 is not None and not isinstance(构建,dict):
        raise 注册表错误('allowBuilds 必须是 YAML 映射')
    #待决名是不含通配、值仍为 pnpm 占位的键
    待决=[]
    允许构建键表=[]
    if isinstance(构建,dict):
        for 构建键,构建值 in 构建.items():
            if isinstance(构建键,str):
                允许构建键表.append(构建键)
            if isinstance(构建键,str) and '*' not in 构建键 and '?' not in 构建键 and 构建值==待决占位:
                待决.append(构建键)
    return {'document':文档,'pending':待决,'keys':允许构建键表,'path':路径}

def 读取忽略构建包名(输出:object)->list:
    '读出一次 pnpm 运行报告为被忽略的构建脚本包名；通配排除'
    匹配=忽略构建.search(输出 or '')
    if 匹配 is None:
        return []
    留下=[]
    for 包名 in 匹配.group(1).split(','):
        包名=包名.strip()
        if 包名!='' and '*' not in 包名 and '?' not in 包名:
            留下.append(包名)
    return 留下

def 记下待决构建(目录:str,输出:object)->list:
    '把失败运行报告为忽略的构建脚本记进策略，再列出全部待决名'
    策略=读取策略(目录)
    现有包名=set(策略['keys'])
    新增=[包名 for 包名 in 读取忽略构建包名(输出) if 包名 not in 现有包名]
    if len(新增)==0:
        return list(策略['pending'])
    文档=策略['document']
    if not isinstance(文档.get('allowBuilds'),dict):
        文档['allowBuilds']={}
    for 包名 in 新增:
        文档['allowBuilds'][包名]=待决占位
    写出=yaml.safe_dump(文档,allow_unicode=True,sort_keys=False)
    原子替换工具.原子写文件(策略['path'],写出,{'mode':0o600})
    return list(策略['pending'])+新增

def 批准构建(目录:str,包名列表:list):
    '持久化批准且不跑脚本；调用方持有配置档清单锁。名称须仍在待决列表'
    策略=读取策略(目录)
    待决=策略['pending']
    for 包名 in 包名列表:
        if 包名 not in 待决:
            raise 装载失败('stale-approval')
    if len(包名列表)==0:
        return
    文档=策略['document']
    if 'allowBuilds' not in 文档 or not isinstance(文档.get('allowBuilds'),dict):
        文档['allowBuilds']={}
    for 包名 in 包名列表:
        文档['allowBuilds'][包名]=True
    写出=yaml.safe_dump(文档,allow_unicode=True,sort_keys=False)
    原子替换工具.原子写文件(策略['path'],写出,{'mode':0o600})
