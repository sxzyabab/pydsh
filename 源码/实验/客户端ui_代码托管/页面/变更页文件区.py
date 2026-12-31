'变更页的文件区、目录树、读取和定位'
from __future__ import annotations
lazy from pywebbridge.元素 import div
lazy from ..差异视图.差异文件 import 差异文件
lazy from ..宿主.本地差异 import 差异过大,没有分叉点,过滤器配置错误
lazy from .变更页公共 import 前面收起行数,样式模块

__all__=[]


class 变更页文件区:
    '文件块、文件树和定位'
    def 取文件表(自身)->list:
        '这一轮差异里的文件'
        if not isinstance(自身.差异,dict):
            return []
        return 自身.差异.get('files') or []

    def 确保差异(自身,目标:dict):
        '已经有差异就不重复读。失败记成可重试的键'
        if 自身.差异 is not None or 自身.错误 is not None:
            return
        属性=自身.属性
        try:
            if 目标['source']['kind']=='local':
                结果=属性['localDiff']({'kind':自身.范围},None)
            else:
                结果=属性['changeRequestDiff'](目标['source']['url'],None)
            if isinstance(结果,dict) and 结果.get('ok') is False:
                异常=结果.get('异常')
                if isinstance(异常,差异过大):
                    自身.错误='变更太大，无法在这里显示'
                elif isinstance(异常,没有分叉点):
                    自身.错误='找不到本分支的分叉点，请选择基准分支或其他范围'
                elif isinstance(异常,过滤器配置错误):
                    自身.错误='无法完整读取 Git 过滤器配置，尚未执行比较。请检查 Git 配置和读取上限后重试'
                else:
                    自身.错误='无法读取变更'
                return
            if isinstance(结果,dict) and 结果.get('ok') is True:
                结果=结果.get('value')
            自身.差异=结果
            自身.错误=None
        except Exception:
            自身.错误='无法读取变更'

    def 读文件(自身,目标:dict,路径:str)->str|None:
        '展开未变更行时读新侧。交给文件的是一份文本，失败就报一次'
        属性=自身.属性
        try:
            if 目标['source']['kind']=='local':
                文本=属性['localText']({'kind':自身.范围},路径)
            else:
                文本=属性['changeRequestText'](目标['source']['url'],自身.差异.get('headSha'),路径)
            if isinstance(文本,dict) and 文本.get('ok') is True:
                文本=文本.get('value')
            return 文本 if isinstance(文本,str) else None
        except Exception:
            if callable(属性.get('report')):
                属性['report']('toast.expandFailed',{'message':''})
            return None

    def 文件子组件(自身,目标:dict,文件表:list)->list:
        '每个文件一块。文件自己按展开的段读新侧文本'
        项=[]
        累计=0
        for 文件 in 文件表:
            默认开=累计<=前面收起行数
            累计=累计+文件.get('additions',0)+文件.get('deletions',0)
            路径=文件['path']

            def 读(路径参数:str,钉目标:dict=目标)->str|None:
                '展开未变更行'
                return 自身.读文件(钉目标,路径参数)

            def 选中(评论:dict,钉目标:dict=目标):
                '打开这一段的评论框'
                自身.开评论(钉目标,评论)

            项.append(('文件:'+路径,差异文件,{
                't':自身.属性.get('t'),
                'file':文件,
                'open':默认开,
                'split':自身.分栏,
                'wrap':自身.换行,
                'copyPath':自身.属性.get('copyPath'),
                'loadText':读,
                'onSelect':选中,
            }))
        return 项

    def 文件描述(自身,文件表:list)->object:
        '按路径取坑。评论框跟在选中文件后面'
        评论路径=None if 自身.评论 is None else 自身.评论.get('path')
        节点=[]
        for 文件 in 文件表:
            路径=文件['path']
            块=自身.取坑('文件:'+路径)
            if 块 is not None:
                节点.append(块)
            if 评论路径==路径:
                编写=自身.取坑('编写')
                if 编写 is not None:
                    节点.append(编写)
        return div({'data-dsh-css':样式模块,'class':'files'},*节点)

    def 树份额(自身,文件表:list)->dict:
        '文件树的份额，隐藏时不声明'
        return {
            'files':文件表,
            'position':自身.树位置,
            't':自身.属性.get('t'),
            'onSelect':自身.滚到,
        }

    def 滚到(自身,路径:str):
        '文件树点中的文件滚进视图。按标识找这一轮的节点'
        根=自身.根
        if 根 is None:
            return
        节点=根.查询元素('#forge-file-'+路径.replace('/','-'))
        if 节点 == None:
            return
        if hasattr(节点,'scrollIntoView'):
            节点.scrollIntoView()
