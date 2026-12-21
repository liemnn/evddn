from odoo import models, fields, api, _
from passlib.context import CryptContext
from odoo.exceptions import UserError, ValidationError
import logging
from odoo.http import request
_logger = logging.getLogger(__name__)

class User(models.Model):
    _inherit = 'res.users'


    #password = fields.Char("Mật khẩu")

    coso_ids = fields.Many2many(comodel_name="ekids.coso"
                                ,relation="ekids_users4coso_ids_rel"
                                ,column1="user_id"
                                ,column2="coso_id"
                                ,string="Quản lý các cơ sở"
                                ,required=True)

