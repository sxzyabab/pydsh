'进度条。分段时完成、进行、待开始和阻塞各占一段'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span
lazy from ..任务.进度 import 任务进度工具,进度度量
lazy from ..样式_时间线 import 样式模块

__all__=['进度视图']


class 进度视图:
    '进度条、百分比文本与虚拟根进度的界面构造'
    @staticmethod
    def 根进度(任务表:list)->进度度量:
        '虚拟根的进度和状态。没有任务时是 0、待开始'
        根=任务进度工具.度量全部(任务表,True).获取(None)
        if 根 is None:
            return 进度度量(0,None,'pending',None)
        return 根

    @staticmethod
    def 百分比文本(进度:float,小数:int)->str:
        '按配置的小数位数显示百分比'
        数=round(进度*100,小数)
        if 小数<=0:
            return str(int(数))+'%'
        return ('%.'+str(小数)+'f')%数+'%'

    @staticmethod
    def 进度条(度量:进度度量,分段:bool,小数:int)->object:
        '返回进度条描述。分段为假时只画一条'
        属性={'class':'timeline-progress','data-dsh-css':样式模块,'data-status':度量.状态}
        if 分段 and 度量.分段 is not None:
            属性['data-segmented']='true'
            属性['role']='img'
            属性['aria-label']=进度视图.百分比文本(度量.进度,小数)
        if 分段 and 度量.分段 is not None:
            块们=[]
            for 段名 in ('done','active','pending','blocked'):
                段=度量.分段.按名(段名)
                宽=max(0,段.份额*100)
                块们.append(span({'data-part':段名},样式={'width':str(宽)+'%'}))
            return div(属性,*块们)
        宽=str(max(0,min(1,度量.进度))*100)+'%'
        return div(属性,span({},样式={'width':宽}))
