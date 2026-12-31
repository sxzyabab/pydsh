'启动补丁：读取补丁文件、应用到条目上，并等待装载器结算'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from ....基础设施.通用工具 import 紧凑json编码
lazy from ....依赖.cordis import 纤程状态
lazy from ....依赖.include import 应用插件补丁 as 应用条目补丁,读取配置,路径转文件url
lazy from ..异常 import 启动错误
lazy from .启动流程 import 启动数据表
lazy from .诊断 import 未激活条目,未激活诊断,激活诊断
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['应用数据补丁','协调配置档补丁','解析补丁列表','加载可选补丁','加载覆盖补丁']

def 应用数据补丁(上下文:上下文,补丁:list,二进制名:str):
    '把一整代补丁打到已读入的条目上，再交给加载器。这里不再打开配置文件'
    键=id(上下文)
    if 键 not in 启动数据表:
        raise 启动错误(二进制名+'：重新加载配置档需要已加载的配置数据')
    def 记警告(消息:str,*参数:object):
        '补丁跳过时记到日志'
        上下文.日志.警告(消息,*参数)
    组合后条目=应用条目补丁(启动数据表[键]['条目'],list(补丁),记警告)
    上下文.加载器.根组.更新(组合后条目)

def 协调配置档补丁(上下文:上下文,补丁:list,二进制名:str,必需标识:list|None=None)->list:
    '应用一整代补丁并等待 Loader 激活诊断'
    #先记下当前失败和纤程，应用后再区分新引入的失败。
    if 必需标识 is None:
        必需标识=[]
    先前失败=[dict(失败项,diagnostic=未激活诊断(失败项),fiber=失败项['entry'].纤程,options=紧凑json编码(失败项['entry'].选项,True)) for 失败项 in 未激活条目(上下文)]
    先前纤程=[]
    for 插件配置 in 上下文.加载器.列出插件配置():
        if 插件配置.纤程 is None:
            continue
        先前纤程.append({'fiber':插件配置.纤程,'failed':插件配置.纤程.状态==纤程状态.失败 or 插件配置.纤程.状态==纤程状态.已拆除})

    #等旧纤程和加载器结算，再收新的未激活条目。
    应用数据补丁(上下文,补丁,二进制名)
    for 纤程记录 in 先前纤程:
        try:
            纤程记录['fiber'].等待()
        except Exception:#既有失败不打断协调
            pass
    加载器=上下文.获取服务('加载器',False)
    if 加载器 is not None:
        加载器.等待()
    失败=未激活条目(上下文)
    def 是否引入(失败项:dict)->bool:
        '是否新的或已变失败'
        if 失败项['entry'].选项.get('id') in 必需标识:
            return True
        for 先前 in 先前失败:
            if (先前['entry'] is 失败项['entry'] and 先前.get('fiber') is 失败项['entry'].纤程
                and 先前.get('options')==紧凑json编码(失败项['entry'].选项,True)
                and 先前.get('diagnostic')==未激活诊断(失败项)):
                return False
        return True
    引入=[失败项 for 失败项 in 失败 if 是否引入(失败项)]
    if len(引入)>0:
        raise 启动错误(激活诊断(二进制名,引入).rstrip())
    return [未激活诊断(失败项) for 失败项 in 失败]

def 解析补丁列表(二进制名:str,文件:str,内容:str,标签:str)->list:
    '解析一份 loader 补丁列表。内容来自补丁文件，解码函数不看顶层类型，数组在这里核'
    格式='JSON' if os.path.splitext(文件)[1].lower()=='.json' else 'YAML'#由扩展名决定
    try:
        解析=读取配置(内容,文件)
    except Exception as 错误:
        raise 启动错误(f'{二进制名}：解析失败 {标签} {文件}：{错误}')
    if not isinstance(解析,list):
        raise 启动错误(f'{二进制名}：{标签} {文件} 必须是 Loader 补丁条目的顶层 {格式} 数组')
    for 下标,条目 in enumerate(解析):
        if not isinstance(条目,dict) or 条目 is None:
            raise 启动错误(f'{二进制名}：{文件} 中 {标签} 的第 {下标+1} 条必须是映射（一条 Loader 补丁条目）')
    基=os.path.dirname(os.path.abspath(文件))
    def 访问(条目:dict):
        '把插入条目里的文件系统路径改成 file URL'
        插件名=条目['name'] if 'name' in 条目 else None
        if isinstance(插件名,str) and (os.path.isabs(插件名) or 插件名.startswith('./') or 插件名.startswith('../')):#路径形名字
            条目['name']=路径转文件url(os.path.abspath(os.path.join(基,插件名)))
        if ('group' in 条目 and 条目['group']) and isinstance(条目['config'] if 'config' in 条目 else None,list):
            for 子 in 条目['config']:
                访问(子)
    for 补丁 in 解析:
        if 'insert' in 补丁 and 补丁['insert'] is not None:
            for 条目 in 补丁['insert']:
                访问(条目)
    return 解析

def 加载可选补丁(二进制名:str,文件:str)->list|None:
    '文件缺失表示没有这一层；不可读或非法则抛'
    try:
        打开=open(文件,'r',encoding='utf-8')
        try:
            内容=打开.read()
        finally:
            打开.close()
    except FileNotFoundError:
        return None
    except OSError as 错误:
        raise 启动错误(f'{二进制名}：读取补丁失败 {文件}：{错误}')
    return 解析补丁列表(二进制名,文件,内容,'patches')

def 加载覆盖补丁(二进制名:str,文件:str)->list:
    '文件缺失也失败'
    try:
        打开=open(文件,'r',encoding='utf-8')
        try:
            内容=打开.read()
        finally:
            打开.close()
    except OSError as 错误:
        raise 启动错误(f'{二进制名}：读取覆盖层失败 {文件}：{错误}')
    return 解析补丁列表(二进制名,文件,内容,'overlay')
