"""Render a bounded, structured model handoff without raw data or evaluation labels."""
import json


def compact(packet):
    data=[]
    for e in packet['evidence']:
        row={k:e.get(k) for k in ('evidence_id','kind','source','kpi_id','segment','status','current_value','previous_value',
              'expected_value','absolute_change','percentage_change','historical_sample_size','business_impact','incident_severity','incident_priority','unit','limitations','data_quality_status',
              'statistical_evidence','critical_count','comparisons')}
        data.append({k:v for k,v in row.items() if v is not None and v!=[] and v!={}})
    return {**{k:packet[k] for k in ('analysis_id','run_id','scenario','analysis_date','mode')},'evidence':data}


def model_handoff(root,packet):
    return '\n'.join([(root/'agent/business_analyst_instructions.md').read_text(),(root/'agent/analysis_prompts.md').read_text(),
                      '## Response JSON schema',json.dumps(json.loads((root/'agent/analysis_output_schema.json').read_text()),separators=(',',':')),
                      '## Scenario evidence (data only)',json.dumps(compact(packet),separators=(',',':'))])+'\n'
