from __future__ import annotations
lazy from collections.abc import Callable as 可调用

__all__=['渲染pdf页']

def 渲染pdf页(文档:object,页号:object,画布:object,信号:object,像素比:object,渲染文本:可调用|None=None)->dict:
    '把一页画进独占画布，返回 CSS 像素。无后端抛错，文本层共用清理'
    if not hasattr(文档,'getPage'):
        raise NotImplementedError('PDF.js 文档后端不可用')
    页=文档.getPage(页号)
    try:
        视口=页.getViewport({'scale':96/72})
        比率=min(像素比,(16777216/(视口['width']*视口['height']))**0.5)#限栅格
        if hasattr(画布,'width'):
            画布.width=max(1,int(视口['width']*比率))
            画布.height=max(1,int(视口['height']*比率))
        任务=页.render({'canvas':画布,'viewport':视口,'transform':None if 比率==1 else [比率,0,0,比率,0,0]})
        文本=渲染文本(页,视口) if 渲染文本 is not None else None
        任务.等待()
        承诺=文本['promise'] if 文本 is not None and 'promise' in 文本 else None
        if 承诺 is not None:
            承诺.等待()
        return {'width':视口['width'],'height':视口['height']}
    finally:
        if hasattr(页,'cleanup'):
            页.cleanup()
