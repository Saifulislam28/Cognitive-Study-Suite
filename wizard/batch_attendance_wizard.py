from odoo import models,fields,api,_
from odoo.exceptions import UserError

class BatchAttendanceWizard(models.TransientModel):
    _name = 'batch.attendance.wizard'
    _description = 'Batch Mass Attendance & Study Logger'
    
    batch_id = fields.Many2one('study.batch', string="Select Batch", required=True)
    course_id = fields.Many2one('study.course', string="Course", required=True)
    date = fields.Date(string='Session Date', default=fields.Date.context_today, required=True)
    topic = fields.Char(string='Topic Under Review', required=True, default='Batch Core Study Session')
    time_spent = fields.Float(string='Deep-Work Hours (Per Student)', required=True, default=2.0)
    productivity_score = fields.Integer(string='Default Productivity Score', default=70)
    
    def action_mass_log_sessions(self):
        self.ensure_one()
        
        if not self.batch_id.student_ids:
            raise UserError(_("This batch does not have any enrolled students! Enroll students first."))
        
        session_obj = self.env['study.session']
        created_count = 0
        
        for student in self.batch_id.student_ids:
            session_obj.create({
                
                'student_id':student.id,
                'course_id':self.course_id.id,
                'date':self.date,
                'topic': self.topic,      
                'time_spent':self.time_spent,
                'score':self.productivity_score
            })
            created_count += 1
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success!'),
                'message': _('Successfully injected %s study session logs for %s.') % (created_count, self.batch_id.name),
                'sticky': False,
                'type': 'success',
                'next': {'type': 'ir.actions.act_window_close'}, # Close wizard window automatically
            }
        }