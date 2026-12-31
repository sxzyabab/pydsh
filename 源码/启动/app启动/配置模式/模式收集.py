'用配置档模块解析、不启动插件地检查已声明 Config 模式'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....依赖.loader import 组,是组插件,模块加载器
lazy from ....依赖.include import 包含插件,应用插件补丁,读取yaml配置,读取json配置
lazy from ....依赖.工具 import 是否表达式节点,路径转文件url,文件url转路径
lazy from ..包解析.包路由 import 安装包路由
lazy from .模式识别 import 是否pydantic模式
lazy from .模式文档 import 构建模式文档
lazy from ..配置档.目录与清单 import 配置文件路径
lazy from ..异常 import 启动错误
lazy from ....依赖.cordis import 读协议槽,配置模式槽,默认插件槽

__all__=['收集配置模式']

内建={'group':组,'include':包含插件}

def 像对象(值:object)->bool:
    '对象或函数；只要能有入口或配置模式就算'
    return 值 is not None and (isinstance(值,dict) or callable(值) or 读协议槽(配置模式槽,值) is not None)

def 配置于(插件:object)->object:
    '读配置模式槽，中文名与英文名都认'
    return 读协议槽(配置模式槽,插件) if 像对象(插件) else None

def 解包(导出:object)->object:
    '取出默认插件。几个名字任一存在就取它，不存在才交回原导出'
    if 导出 is None:
        return None
    for 名 in 默认插件槽:
        if hasattr(导出,名):
            return getattr(导出,名)
    return 导出

def 校验元数据(行:dict):
    'id/name 必须字面字符串'
    for 键 in ('id','name'):
        值=行.get(键)
        if 值 is not None and not isinstance(值,str):
            raise 启动错误(键+' 必须是字面字符串')
    组值=行.get('group')
    if 组值 is not None and not isinstance(组值,bool):
        raise 启动错误('group 必须是字面布尔值或 null')

def 校验条目(值:object):
    '条目必须带字面插件名'
    if not isinstance(值,dict) or not isinstance(值.get('name'),str):
        raise 启动错误('每个条目必须是带字面插件名的映射')
    校验元数据(值)

def 条目列表(值:object)->list:
    '字面条目列表'
    if 值 is None:
        raise 启动错误('缺少条目列表配置')
    if not isinstance(值,list):
        raise 启动错误('需要字面条目列表；不求值配置表达式')
    return 值

def 包含补丁(值:object)->list|None:
    '字面补丁列表'
    if 值 is None:
        return None
    if not isinstance(值,list):
        raise 启动错误('include 补丁必须是字面补丁列表；不求值配置表达式')
    for 补丁 in 值:
        if not isinstance(补丁,dict) or 是否表达式节点(补丁):
            raise 启动错误('include 补丁必须是字面映射；不求值配置表达式')
        校验元数据(补丁)
        if 补丁.get('insert') is not None:
            条目列表(补丁['insert'])
    return 值

def 收集配置模式(配置档:dict,条目:list,解析:dict,诊断:list|None=None)->dict:
    '从载体插件条目行与根树补丁生成 JSON Schema，不应用插件、不求值表达式'
    if 诊断 is None:
        诊断=[]
    结果={'entries':[],'diagnostics':list(诊断)}
    按选项={}
    拦截=安装包路由(解析)
    try:
        加载器实例=模块加载器.从内部()
        if 加载器实例 is None:
            raise 启动错误('转储配置模式需要配置档解析所用的模块加载器')
        载体缓存={}
        def 载体(插件:object,基址:str)->str|None:
            '识别 group/include 载体'
            if 插件 is 组:
                return 'group'
            if 插件 is 包含插件:
                return 'include'
            if not 像对象(插件) or not 是组插件(插件):
                return None
            载体插件=载体缓存.get(基址)
            if 载体插件 is None:
                try:
                    组导出=加载器实例.import_('@deepseek-ai/cordis-plugin-group',基址,{})
                    组插件=解包(组导出)
                except Exception:
                    组插件=None
                try:
                    含导出=加载器实例.import_('@deepseek-ai/cordis-plugin-include',基址,{})
                    含插件=解包(含导出)
                except Exception:
                    含插件=None
                载体插件={'group':组插件,'include':含插件}
                载体缓存[基址]=载体插件
            if 插件 is 载体插件['group']:
                return 'group'
            if 插件 is 载体插件['include']:
                return 'include'
            raise 启动错误('无法识别的 Loader 树载体；子收集请使用 cordis:group 或 cordis:include')
        祖先=set()
        def 报告(路径:str,错误:object):
            '记下错误诊断，不含绝对路径'
            消息=错误 if isinstance(错误,str) else str(错误)
            结果['diagnostics'].append({'level':'error','path':路径,'message':消息})
        def 警告(路径:str)->可调用:
            '带路径的警告函数'
            def 记(消息:str,*参数:object):
                '展开 %C'
                下标=[0]
                def 替(_:object)->str:
                    '下一参数'
                    值=参数[下标[0]] if 下标[0]<len(参数) else None
                    下标[0]+=1
                    return 紧凑json编码(值)
                import re
                结果['diagnostics'].append({'level':'warning','path':路径,'message':re.sub(r'%C',替,消息)})
            return 记
        def 走包含(配置:object,基址:str,路径:str):
            '走 include 子树'
            #include 配置必须是字面对象，path 也必须是字面路径。
            if 配置 is None:
                raise 启动错误('缺少 include 配置')
            if not isinstance(配置,dict) or 是否表达式节点(配置):
                raise 启动错误('include 配置必须是字面量；不求值配置表达式')
            if not isinstance(配置.get('path'),str):
                raise 启动错误('include 路径必须是字面量；不求值配置表达式')
            文件名=文件url转路径(路径转文件url(os.path.join(文件url转路径(基址) if 基址.startswith('file:') else 基址,配置['path'])))
            扩展=os.path.splitext(文件名)[1]
            if 扩展 not in ('.json','.yaml','.yml'):
                raise 启动错误('不支持的 include 扩展名 '+紧凑json编码(扩展))
            try:
                规范=os.path.realpath(文件名)
            except OSError as 错误:
                if getattr(错误,'errno',None)!=2:
                    raise 错误
                规范=文件名
            if 规范 in 祖先:
                raise 启动错误('include cycle')
            #文件缺失且给了 initial 就用 initial，否则拒绝。
            内容=None
            源=None
            try:
                文件=open(文件名,'r',encoding='utf-8')
                try:
                    内容=文件.read()
                finally:
                    文件.close()
            except OSError as 错误:
                if getattr(错误,'errno',None)!=2:
                    raise 错误
                源=配置.get('initial')
                if 源 is None:
                    raise 启动错误('找不到 include 文件')
            if 内容 is not None:
                try:
                    源=读取json配置(内容) if 扩展=='.json' else 读取yaml配置(内容)
                except Exception as 错误:
                    位置=''
                    标记=getattr(错误,'problem_mark',None)
                    if 标记 is not None:
                        位置=f' 第 {标记.line+1} 行, 第 {标记.column+1} 列'
                    raise 启动错误(('JSON' if 扩展=='.json' else 'YAML')+' include 非法'+位置)
            #读到的列表套上补丁后再走子条目；环在离开时拆掉。
            补丁=包含补丁(配置.get('patches'))
            行表=条目列表(源)
            try:
                子=应用插件补丁(list(行表),补丁,警告(路径))
            except Exception as 错误:
                raise 启动错误('无法组合 include 补丁；子声明不可用') from 错误
            祖先.add(规范)
            try:
                走(子,路径转文件url(os.path.dirname(文件名)+os.sep),路径+'/include')
            finally:
                祖先.discard(规范)
        def 走(行表:list,基址:str,前缀:str):
            '走条目行'
            #先记下每一行；校验失败只记诊断，不导入。
            for 下标,值 in enumerate(行表):
                路径=f'{前缀}/{下标}'
                身份=值 if isinstance(值,dict) else None
                条目项={'path':路径,'status':'error'}
                if isinstance((身份 or {}).get('id'),str):
                    条目项['id']=身份['id']
                if isinstance((身份 or {}).get('name'),str):
                    条目项['name']=身份['name']
                结果['entries'].append(条目项)
                try:
                    校验条目(值)
                except Exception as 错误:
                    报告(路径,错误)
                    continue
                条目项['status']='absent'
                按选项[id(值)]=条目项
                #导入后只认 Config 槽；group 与 include 再往下走。
                插件=None
                try:
                    插件名=值['name']
                    if 插件名.startswith('cordis:'):
                        内建名=插件名[7:]
                        if 内建名 not in 内建:
                            raise 启动错误('未知的 Cordis 内置项 '+紧凑json编码(插件名))
                        导出=内建[内建名]
                    else:
                        导出=加载器实例.import_(插件名,基址,{})
                    插件=解包(导出)
                    模式=配置于(插件)
                    if 模式 is not None:
                        if not 是否pydantic模式(模式):
                            条目项['status']='unsupported'
                            报告(路径,'Config 不是 pydantic 模型类')
                        else:
                            条目项['status']='schema'
                            条目项['配置模式']=模式
                except Exception as 错误:
                    条目项['status']='error'
                    报告(路径,错误)
                try:
                    种类=载体(插件,基址)
                    if 种类 is None:
                        continue
                    条目项['tree']=种类
                    if 值.get('config') is None and 值.get('group') is not True and (值.get('disabled') is True or 是否表达式节点(值.get('disabled'))):
                        continue
                    if 种类=='group':
                        走(条目列表(值.get('config')),基址,路径+'/config')
                    else:
                        走包含(值.get('config'),基址,路径)
                except Exception as 错误:
                    报告(路径,错误)
        走(条目,路径转文件url(配置文件路径(配置档['dir'])),'')
        目标={}
        def 索引目标(行表:list):
            'last-id-wins 补丁目标'
            for 配置行 in 行表:
                if not isinstance(配置行,dict):
                    continue
                标识=配置行.get('id')
                if isinstance(标识,str) and 标识:
                    条目项=按选项.get(id(配置行))
                    if 条目项 is not None:
                        目标[标识]=条目项
                    elif 标识 in 目标:
                        del 目标[标识]
                if 配置行.get('group') and isinstance(配置行.get('config'),list):
                    索引目标(配置行['config'])
        索引目标(条目)
        return 构建模式文档(配置档['name'],结果['entries'],目标,结果['diagnostics'])
    finally:
        拦截.拆除()
