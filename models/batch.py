from odoo import models, fields

class StudyBatch(models.Model):
    _name = 'study.batch'
    _description = 'Cognitive Study Batch'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Batch Name', required=True, tracking=True)
    code = fields.Char(string='Batch Code', required=True)
    
    student_ids = fields.One2many( 'study.student', 'batch_id', string='Enrolled Students')