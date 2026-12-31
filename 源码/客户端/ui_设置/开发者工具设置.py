'ui-settings 命名空间的用户字段'
lazy from pydantic import BaseModel,ConfigDict,Field

__all__=['开发者工具命名空间','开发者工具设置']

开发者工具命名空间='ui-settings'#开发界面与 HTML 预览的设置命名空间


class 开发者工具设置(BaseModel):
    '开发界面与 HTML 预览的开关。新安装和缺值时打开完整界面'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    启用:bool=Field(True,alias='enabled',description='是否打开完整开发界面')
