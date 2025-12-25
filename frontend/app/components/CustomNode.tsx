import React, { memo } from 'react';
import { Handle, Position, NodeProps } from 'reactflow';

export type NodeStatus = 'ghost' | 'committed' | 'critical';

export interface CustomNodeData {
  label: string;
  type: string;
  capacity?: number;
  cost?: number;
  status: NodeStatus;
}

const CustomNode = ({ data }: NodeProps<CustomNodeData>) => {
  const { label, type, capacity, cost, status } = data;

  let styleClasses = "px-4 py-2 rounded-md bg-white min-w-[150px] transition-all duration-300";
  
  // Base styles
  styleClasses += " border-2";

  // Status specific styles
  if (status === 'ghost') {
    styleClasses += " opacity-50 border-dashed border-blue-500 text-gray-500";
  } else if (status === 'committed') {
    styleClasses += " opacity-100 border-solid border-black text-black shadow-md";
  } else if (status === 'critical') {
    styleClasses += " opacity-100 border-solid border-red-500 text-red-600 animate-pulse-border shadow-lg";
  }

  return (
    <div className={styleClasses}>
      <Handle type="target" position={Position.Top} className="w-3 h-3 bg-gray-500" />
      
      <div className="font-bold text-sm text-center border-b pb-1 mb-1 border-gray-200">
        {type}
      </div>
      
      <div className="text-center font-medium">
        {label}
      </div>

      {(capacity !== undefined || cost !== undefined) && (
        <div className="mt-2 text-xs text-gray-500 flex flex-col gap-1">
          {capacity !== undefined && <div>Cap: {capacity}</div>}
          {cost !== undefined && <div>Cost: ${cost}</div>}
        </div>
      )}

      <Handle type="source" position={Position.Bottom} className="w-3 h-3 bg-gray-500" />
    </div>
  );
};

export default memo(CustomNode);
