import json
from odoo import models,fields,api,_
from odoo.exceptions import UserError,ValidationError

class StudyDataSyncWizard(models.TransientModel):
    _name = 'study.data.sync.wizard'
    _description = 'External JSON Data Sync Wizard'
    
    json_data = fields.Text(string="Paste JSON Payload Here", required=True)
    student_id = fields.Many2one('study.student', string="Target Student",required=True)
    
    def action_process_sync(self):
        self.ensure_one()
        
        try:
            parsed_logs = json.loads(self.json_data)
        except Exception:
            raise UserError(_("Invalid JSON Format! Please check your commas and brackets."))
        
        if isinstance(parsed_logs,dict):
            parsed_logs = [parsed_logs]
        
        created_count = 0
        skipped_count = 0 
        
        for log in parsed_logs:
            course_code = log.get('course_code')
            time_spent = float(log.get('time_spent' if 'time_spent' in log else 'duration', 0.0))
            topic = log.get('topic','Imported Session Log')
            log_date = log.get('date')
            evaluation_score = int(log.get('score', 0))
            
            if evaluation_score < 0 or evaluation_score > 100:
                raise ValidationError(_("🛑 Wizard Interception: Cannot import session. Score %s is out of logical boundaries (0-100%%)!") % evaluation_score)
            
            if time_spent <= 0.0:
                raise ValidationError(_("🛑 Wizard Interception: Cannot import session. Duration %s hours cannot be zero or negative!") % time_spent)
            
            course = self.env['study.course'].search([('code', '=', course_code)], limit=1)
            
            if course:
                session_vals = {
                    
                    'student_id': self.student_id.id,
                    'course_id': course.id,
                    'topic': topic,
                    'time_spent': time_spent,
                    'score': evaluation_score,
                    'state': 'submitted'
                }
                
                if log_date:
                    session_vals['date'] = log_date
                    
                self.env['study.session'].create(session_vals)
                created_count  += 1
            else:
                skipped_count += 1
        
        return {
            
            'type':'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                
                'title': _('Sync Operation Completed'),
                'message': _('Successfully imported %s sessions. (Skipped %s due to unknown course codes)') % (created_count, skipped_count),
                'sticky': False,
                'next': {'type': 'ir.actions.act_window_close'}, 
            }
        }