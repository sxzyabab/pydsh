'序列化偏好事务。存储所有者只发布已接受写入或读取诊断'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from uuid import uuid4
lazy from .配置文档 import 编辑快捷键文档,有效快捷键,解析快捷键文档
lazy from .异常 import 快捷键错误

__all__=[
    '初始快捷键配置','快捷键持久化',
]

def 初始快捷键配置()->dict:
    '适配器还没读到文档时的快照。命令先不启用'
    return {
        'revision':str(uuid4()),
        'sequence':0,
        'document':{'schemaVersion':1,'profiles':{}},
        'status':'loading',
        'error':None,
        'usingDefaults':True,
    }

class 快捷键持久化:
    'localStorage 与 Electron 原子文件适配器共享的单写协调器'
    def __init__(自身,存储:object,运行时:str,平台:str,写前重读:bool,发布:可调用,页面:object):
        if 页面 is None:
            raise 快捷键错误('快捷键持久化没有页面')
        自身.存储=存储
        自身.页面=页面#诊断写到这一页
        自身.运行时=运行时
        自身.平台=平台
        自身.写前重读=写前重读
        自身.发布=发布
        自身.快照=初始快捷键配置()
        自身.原文=None
        自身.原文已读=False#未读过时与存着的 null 区分开
        自身.定义表=None
        自身.活跃=True

    def 设定定义(自身,定义表:list|None):
        '安装或撤销产品目录，并失效其上一寿命的草稿'
        自身.定义表=定义表
        自身.接受(dict(自身.快照))

    def 拆除(自身):
        '停止接受编辑或发布迟到的完成'
        自身.活跃=False

    def 读当前(自身)->dict:
        '读当前文件。失败保留上次已接受文档，并禁用普通写入'
        return 自身.读取()

    def 编辑(自身,编辑:dict,修订:str)->dict:
        '比较草稿 revision、校验完整候选，再持久化后发布'
        if 自身.写前重读:
            自身.读取()
        def 结果(状态:str)->dict:
            '带当前快照的分类结果'
            return {'status':状态,'snapshot':自身.快照}
        if not 自身.活跃 or 自身.定义表 is None or 自身.快照['status']=='loading':
            return 结果('not-ready')
        if 修订!=自身.快照['revision']:
            return 结果('stale')
        if 自身.快照['status']=='unreadable':
            return 结果('unreadable')
        类型=编辑['type']
        if 类型 in ('set','reset'):#单条须可编辑
            命中=False
            for 行 in 自身.定义表:
                if 行['id']==编辑['id'] and 行.get('fixed') is None:#没有 fixed 才是可编辑命令
                    命中=True
                    break
            if not 命中:
                return 结果('not-ready')
        文档=编辑快捷键文档(自身.快照['document'],编辑,自身.运行时,自身.平台)
        行表=有效快捷键(自身.定义表,文档,自身.运行时,自身.平台)
        #候选写盘前先看相关行有没有问题，以及这次 set 挤了谁
        非法=None
        for 行 in 行表:
            if (类型=='reset-all' or 行['id']==编辑.get('id')) and (行['issue'] is not None or len(行['conflicts'])>0):
                非法=行
                break
        挤出=None
        if 类型=='set':
            for 行 in 行表:
                if 编辑['id'] in 行['conflicts']:#这一行被本次编辑挤掉
                    挤出=行
                    break
        if 非法 is not None or 挤出 is not None:
            出=结果('conflict')
            if 非法 is not None and 非法['issue'] is not None:
                出['issue']=非法['issue']
            if 非法 is not None and len(非法['conflicts'])>0:
                出['conflicts']=list(非法['conflicts'])
            elif 挤出 is not None:
                出['conflicts']=[挤出['id']]
            else:
                出['conflicts']=[]
            return 出
        try:
            原文=json.dumps(文档,ensure_ascii=False,indent=2)+'\n'#美化 JSON 并补换行
            自身.存储.write(原文)
            自身.原文=原文
            自身.原文已读=True
            自身.接受({**自身.快照,'document':文档,'status':'ready','error':None,'usingDefaults':False})
            return 结果('saved')
        except Exception:#写入失败时适配器保留上一份完整文档
            return 结果('write-failed')

    def 接受(自身,快照:dict):
        '换修订、推进序号并发布'
        自身.快照={
            **快照,
            'sequence':自身.快照['sequence']+1,
            'revision':str(uuid4()),
        }
        if not 自身.活跃:
            return
        try:
            自身.发布(自身.快照)
        except Exception as 错误:
            自身.页面.console['error']('快捷键配置订阅失败：',错误)

    def 读取(自身)->dict:
        '读存储。失败保留上次已接受文档'
        try:
            原文=自身.存储.read()
        except Exception:
            if 自身.快照['error']!='read':#同一种读失败不重复发布
                自身.接受({**自身.快照,'status':'unreadable','error':'read'})
            return 自身.快照
        if 自身.原文已读 and 原文==自身.原文 and 自身.快照['error']!='read':
            return 自身.快照
        自身.原文=原文
        自身.原文已读=True
        文档=解析快捷键文档(原文)
        if isinstance(文档,str):
            自身.接受({**自身.快照,'status':'unreadable','error':文档})
        else:
            自身.接受({**自身.快照,'document':文档,'status':'ready','error':None,'usingDefaults':原文 is None})#没有原文时仍用产品默认
        return 自身.快照
