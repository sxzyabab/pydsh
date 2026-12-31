'变更请求生命周期字形，以及检查结果字形'
from __future__ import annotations
lazy from ....客户端.ui_基础界面组件 import circle,path,svg

__all__=['变更请求字形','检查字形']

形状={
    'open':(
        circle({'cx':'4','cy':'3.5','r':'1.6'}),
        circle({'cx':'4','cy':'12.5','r':'1.6'}),
        circle({'cx':'12','cy':'12.5','r':'1.6'}),
        path({'d':'M4 5.1V10.9'}),
        path({'d':'M12 10.9V6.6C12 5.5 11.1 4.6 10 4.6H8.2'}),
        path({'d':'M9.6 3L8 4.6L9.6 6.2'}),
    ),
    'blocked':(
        path({'d':'M2.6 2.1L5.4 4.9M5.4 2.1L2.6 4.9'}),
        circle({'cx':'4','cy':'12.5','r':'1.6'}),
        circle({'cx':'12','cy':'12.5','r':'1.6'}),
        path({'d':'M4 5.6V10.9'}),
        path({'d':'M12 10.9V6.6C12 5.5 11.1 4.6 10 4.6H8.2'}),
        path({'d':'M9.6 3L8 4.6L9.6 6.2'}),
    ),
    'draft':(
        circle({'cx':'4','cy':'3.5','r':'1.6'}),
        circle({'cx':'4','cy':'12.5','r':'1.6'}),
        circle({'cx':'12','cy':'12.5','r':'1.6'}),
        path({'d':'M4 5.1V10.9M12 10.4V9.6M12 7.9V7.1M12 5.4V4.6'}),
    ),
    'merged':(
        circle({'cx':'4.5','cy':'3.5','r':'1.6'}),
        circle({'cx':'4.5','cy':'12.5','r':'1.6'}),
        circle({'cx':'11.5','cy':'8','r':'1.6'}),
        path({'d':'M4.5 5.1V10.9M4.5 5.1C4.5 7 6.5 8 9.9 8'}),
    ),
    'closed':(
        circle({'cx':'4','cy':'3.5','r':'1.6'}),
        circle({'cx':'4','cy':'12.5','r':'1.6'}),
        circle({'cx':'12','cy':'12.5','r':'1.6'}),
        path({'d':'M4 5.1V10.9M12 10.9V8.6M10.4 3.2L13.6 6.4M13.6 3.2L10.4 6.4'}),
    ),
}
形状['unknown']=形状['open']
检查形状={
    'success':(path({'d':'M3 8.5L6.2 11.5L13 4.5'}),),
    'failure':(path({'d':'M4 4L12 12M12 4L4 12'}),),
    'pending':(circle({'cx':'8','cy':'8','r':'5'}),),
}
检查类={'success':'pass','failure':'fail','pending':'running'}


def 变更请求字形(tone:object=None,tinted:bool=True,label:object=None,size:int=15)->object:
    '按生命周期画变更请求。着色时用状态色，否则跟随当前文字色'
    色调=tone if tone in 形状 else 'open'
    表={
        'viewBox':'0 0 16 16','width':str(size),'height':str(size),
        'fill':'none','stroke':'currentColor',
        'stroke-width':'1.4',
        'stroke-linecap':'round','stroke-linejoin':'round',
    }
    if tinted is not False:
        表['class']='tinted'
        表['data-tone']=色调
    if isinstance(label,str):
        表['role']='img'
        表['aria-label']=label
    else:
        表['aria-hidden']='true'
    return svg(表,*形状[色调])


def 检查字形(state:object=None)->object:
    '检查通过、失败或进行中。表外的状态按 pending 处理'
    状态=state if state in 检查形状 else 'pending'
    return svg({
        'viewBox':'0 0 16 16','width':'14','height':'14',
        'fill':'none','stroke':'currentColor',
        'class':检查类[状态],
        'aria-hidden':'true',
    },*检查形状[状态])
