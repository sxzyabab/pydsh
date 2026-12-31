'导入、导出和删除。导出用检查点文本，导入把文本交给请求器'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import a,button,div,input,label,span
lazy from pywebbridge.js import new as 新建
lazy from ..任务.检查点 import 检查点
lazy from ..样式_时间线 import 样式模块
lazy from ....基础设施.通用工具 import 当前毫秒
if 仅类型检查:
    from .动作 import 任务请求器

__all__=['树转移视图']


class 勾选项(label):
    '一个复选框和它的说明'
    def __init__(自身,勾属性:dict,文字:str):
        '复选框属性由调用方给，说明文字跟在后面'
        super().__init__({},input(勾属性),span({},文字))


class 树转移视图:
    '选文件导入、导出当前树和删除当前树的界面动作'
    @staticmethod
    def 生成(树:dict|None,批注表:list,会话标识:str,请求器:任务请求器|None,完成:可调用,能力:object,窗口:object)->object:
        '三个动作：选文件导入、导出当前树、删除当前树'
        说明=div({'class':'timeline-muted','data-dsh-css':样式模块,'data-timeline-transfer-note':''},
            '选择用「导出任务树」保存的 .timeline.json 文件，导入后是一棵独立的任务树')

        def 选定(事件:object=None):
            '读完文件再导入'
            文件=getattr(事件,'target',None)
            if 文件 is None:
                return
            列表=文件.files
            if 列表 is None or len(列表)==0:
                return
            读者=新建(窗口.FileReader)

            def 读完(_结果:object=None):
                '文本交给导入'
                文本=读者.result
                if not isinstance(文本,str):
                    return
                根=文件.closest('.timeline-transfer')
                容器=根.查询元素('[data-timeline-transfer-note]')
                副本=根.查询元素('[data-timeline-transfer-copy]').checked is True
                继续=根.查询元素('[data-timeline-transfer-continue]').checked is True
                try:
                    请求器.导入树(会话标识,{
                        'id':'import-'+str(当前毫秒()),
                        'content':文本,
                        'copy':副本,
                        'continue':继续,
                    })
                except Exception as 错误:
                    容器.textContent=str(错误)
                    return
                完成()

            读者.addEventListener('load',读完)
            读者.readAsText(列表[0])

        def 点击_导出按钮(_事件:object=None):
            '下载当前树的检查点'
            点=检查点.从树(树,批注表,当前毫秒(),会话标识)
            树转移视图.下载(能力,窗口,点.到文本(),树['id']+'.timeline.json')

        def 点击_删除按钮(事件:object=None):
            '确认后移除。失败写在说明上'
            问=f'删除本会话中的「{树["title"]}」及其讨论？可导入此前导出的副本恢复任务树。对话和报告会保留，智能体会收到删除通知。'
            if 窗口.confirm(问) is not True:
                return
            容器=getattr(事件,'target').closest('.timeline-transfer').查询元素('[data-timeline-transfer-note]')
            try:
                请求器.移除树(会话标识,树['id'],False)
            except Exception as 错误:
                容器.textContent=str(错误)
                return
            完成()

        子节点=[
            说明,
            勾选项({'type':'checkbox','data-timeline-transfer-continue':''},
                '导入后让智能体接着做（会在对话里发一条消息）'),
            勾选项({'type':'checkbox','data-timeline-transfer-copy':''},
                '重复导入时创建另一个副本'),
            label({},'选择文件…',input({
                'type':'file','accept':'.json,.timeline.json','已变更时':选定,
            })),
        ]
        if 树 is not None:
            子节点.append(button({'type':'button','被点击时':点击_导出按钮},'导出任务树'))
            子节点.append(button({
                'type':'button','class':'timeline-delete','data-dsh-css':样式模块,
                '被点击时':点击_删除按钮,
            },'删除任务树'))
        return div({'class':'timeline-transfer','data-dsh-css':样式模块},*子节点)

    @staticmethod
    def 下载(能力:object,窗口:object,文本:str,文件名:str):
        '用临时链接把检查点交给浏览器下载'
        块=新建(窗口.Blob,[文本],{'type':'application/json'})
        地址=窗口.URL.createObjectURL(块)
        链=能力.会话.创建元素(a({'href':地址,'download':文件名}))
        能力.会话.页面主体节点().追加子节点(链)
        链.click()
        链.remove()
        窗口.URL.revokeObjectURL(地址)
