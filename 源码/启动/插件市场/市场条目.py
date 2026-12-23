'市场条目的安装事实标注：版本比较、安装状态与运行时兼容'
from __future__ import annotations
import re
from urllib.parse import urlparse
from ...工具.插件市场索引 import 安装目标工具
from ..app启动 import 评估插件兼容#与安装时相同的兼容性

__all__=['条目于','安装于','兼容于','注册表主机']

版本表达式=re.compile(r'^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$')#SemVer

def 拆版本(文本:object)->tuple|None:
    '合法 SemVer 拆成主次补丁和先行段。不合法则没有。不接受 v 前缀；先行段保持一整段，数字标识允许前导零。账号目录的解析版本接受可选 v 前缀，数字标识不允许前导零，并把先行段拆成列表'
    if not isinstance(文本,str):
        return None
    匹配=版本表达式.fullmatch(文本)
    if 匹配 is None:
        return None
    return (int(匹配.group(1)),int(匹配.group(2)),int(匹配.group(3)),匹配.group(4))

def 有先行(文本:object)->bool:
    '版本带先行段。不合法则没有，对齐 semver.prerelease'
    拆开=拆版本(文本)
    return 拆开 is not None and 拆开[3] is not None

def 比较标识(左标识:str,右标识:str)->int:
    '先行标识：纯数字按数值，数字小于非数字'
    左是数=左标识.isdigit()
    右是数=右标识.isdigit()
    if 左是数 and 右是数:
        左值=int(左标识)
        右值=int(右标识)
        return (左值>右值)-(左值<右值)#-1、0、1
    if 左是数:#数字标识小于非数字
        return -1
    if 右是数:
        return 1
    if 左标识>右标识:
        return 1
    if 左标识<右标识:
        return -1
    return 0

def 比较先行(左段:str|None,右段:str|None)->int:
    '没有先行段的正式版更大。字段多的一方在共同前缀相同时更大'
    if 左段 is None and 右段 is None:
        return 0
    if 左段 is None:
        return 1
    if 右段 is None:
        return -1
    左标识表=左段.split('.')
    右标识表=右段.split('.')
    长度=max(len(左标识表),len(右标识表))
    for 下标 in range(长度):
        if 下标>=len(左标识表):
            return -1
        if 下标>=len(右标识表):
            return 1
        标识差=比较标识(左标识表[下标],右标识表[下标])
        if 标识差!=0:
            return 标识差
    return 0

def 版本更大(左文本:object,右文本:object)->bool:
    '左是否严格大于右。任一不合法则为假。账号目录的版本不低于是大于等于，非法则抛 TypeError'
    左拆=拆版本(左文本)
    右拆=拆版本(右文本)
    if 左拆 is None or 右拆 is None:
        return False
    if 左拆[:3]!=右拆[:3]:
        return 左拆[:3]>右拆[:3]
    return 比较先行(左拆[3],右拆[3])>0

def 条目于(插件:dict,组合包表:list,豁免:dict,运行时版本:str)->dict:
    '给一页里的插件补上默认版本、安装状态和每个版本的兼容性'
    版本表=[]
    for 版本 in 插件['versions']:
        一项=dict(版本)
        一项['install']=安装目标工具.市场安装目标(插件['name'],版本)
        一项['compatibility']=兼容于(插件['name'],版本,豁免,运行时版本)
        版本表.append(一项)
    兼容版本=[版本 for 版本 in 版本表 if 版本['compatibility']['compatible']]
    有正式版=any(not 有先行(版本['version']) for 版本 in 插件['versions'])
    默认版本=None
    for 版本 in 兼容版本:
        if not 有正式版 or not 有先行(版本['version']):
            默认版本=版本['version']
            break
    度量=默认版本
    if 度量 is None and len(版本表)>0:
        度量=版本表[0]['version']
    if 度量 is None:
        度量=''
    条目=dict(插件)
    条目['versions']=版本表
    if 默认版本 is not None:
        条目['defaultVersion']=默认版本
    条目['installation']=安装于(插件['name'],度量,组合包表)
    return 条目

def 安装于(名称:str,版本:str,组合包表:list)->dict:
    '按包名对照配置档里的组合包'
    组合=None
    for 候选 in 组合包表:
        if 候选.get('name')==名称:
            组合=候选
            break
    if 组合 is None or (not 组合.get('installed') and 组合.get('availability')!='installation'):
        return {'status':'not-installed'}
    if not 组合.get('installed'):
        结果={'status':'provided'}
        if 组合.get('version') is not None:
            结果['installedVersion']=组合['version']
        return 结果
    if 组合.get('version') is None:
        return {'status':'different-version'}
    已装版本=组合['version']
    if 已装版本==版本:
        return {'status':'installed','installedVersion':已装版本}
    更新=拆版本(已装版本) is not None and 版本更大(版本,已装版本)
    return {'status':'update-available' if 更新 else 'different-version','installedVersion':已装版本}

def 兼容于(名称:str,版本:dict,豁免:dict,运行时版本:str)->dict:
    'engines.dsh 与版本豁免，和安装检查相同'
    清单={'name':名称,'version':版本['version']}
    引擎=版本.get('engines') or {}
    if 引擎.get('dsh') is not None:
        清单['engines']={'dsh':引擎['dsh']}
    问题=评估插件兼容(清单,豁免,运行时版本)
    if 问题 is None:
        return {'compatible':True}
    return {'compatible':False,'runtimeVersion':问题['runtimeVersion'],'requirements':问题['requirements'],'exempted':问题['exempted']}

def 注册表主机(注册表:object)->str:
    '注册表网址的主机。没有主机则空串'
    if not isinstance(注册表,str):
        return ''
    主机=urlparse(注册表).hostname
    return '' if 主机 is None else 主机.lower()
