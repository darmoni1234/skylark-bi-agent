import { ChatResponse, LeadershipUpdateResponse, DataStatusResponse, UserSettings } from '../types';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export async function sendChatMessage(
  message: string,
  settings?: UserSettings,
  conversationId?: string
): Promise<ChatResponse> {
  const payload: Record<string, any> = {
    message,
    conversation_id: conversationId
  };

  if (settings) {
    if (settings.mondayToken) payload.override_token = settings.mondayToken;
    if (settings.dealsBoardId) payload.override_deals_board_id = settings.dealsBoardId;
    if (settings.workOrdersBoardId) payload.override_work_orders_board_id = settings.workOrdersBoardId;
    if (settings.openaiKey) payload.override_openai_key = settings.openaiKey;
  }

  const response = await fetch(`${API_BASE_URL}/api/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`API Error (${response.status}): ${errText}`);
  }

  return await response.json();
}

export async function getLeadershipUpdate(settings?: UserSettings): Promise<LeadershipUpdateResponse> {
  const params = new URLSearchParams();
  if (settings?.mondayToken) params.append('token', settings.mondayToken);
  if (settings?.dealsBoardId) params.append('deals_board_id', settings.dealsBoardId);
  if (settings?.workOrdersBoardId) params.append('work_orders_board_id', settings.workOrdersBoardId);

  const url = `${API_BASE_URL}/api/leadership-update${params.toString() ? '?' + params.toString() : ''}`;
  const response = await fetch(url);

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`Failed to fetch leadership update: ${errText}`);
  }

  return await response.json();
}

export async function getDataStatus(settings?: UserSettings): Promise<DataStatusResponse> {
  const params = new URLSearchParams();
  if (settings?.mondayToken) params.append('token', settings.mondayToken);
  if (settings?.dealsBoardId) params.append('deals_board_id', settings.dealsBoardId);
  if (settings?.workOrdersBoardId) params.append('work_orders_board_id', settings.workOrdersBoardId);

  const url = `${API_BASE_URL}/api/data-status${params.toString() ? '?' + params.toString() : ''}`;
  const response = await fetch(url);

  if (!response.ok) {
    const errText = await response.text();
    throw new Error(`Failed to fetch data status: ${errText}`);
  }

  return await response.json();
}

export async function getSampleQueries(): Promise<Record<string, string[]>> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/sample-queries`);
    if (response.ok) {
      return await response.json();
    }
  } catch (e) {
    console.warn('Fallback to built-in sample queries', e);
  }
  return {
    pipeline: [
      "How is our pipeline looking this quarter?",
      "Which sector has the largest pipeline?",
      "What is our total pipeline value?",
      "Which deals are most likely to close?"
    ],
    revenue: [
      "How much revenue have we generated?",
      "Which sector generates the most revenue?",
      "What are the largest completed work orders?"
    ],
    operations: [
      "Are there delayed work orders?",
      "Which projects are at risk?",
      "What is the status of our work orders?"
    ],
    leadership: [
      "Give me a leadership update."
    ]
  };
}
