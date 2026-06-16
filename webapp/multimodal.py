import json
from typing import Optional, List, Dict, Any

class MultimodalIndex:
    def __init__(self):
        self.images = []
    
    def extend_tree_with_images(self, tree, images: List[Dict[str, Any]]):
        if isinstance(tree, list):
            for node in tree:
                for page_img in images:
                    self._insert_image_to_tree(node, page_img)
        elif isinstance(tree, dict):
            for page_img in images:
                self._insert_image_to_tree(tree, page_img)
        return tree
    
    def _insert_image_to_tree(self, node: Dict[str, Any], image: Dict[str, Any]):
        if 'start_index' not in node or 'end_index' not in node:
            if 'nodes' in node:
                for child in node['nodes']:
                    self._insert_image_to_tree(child, image)
            return
        
        start = node.get('start_index', 0)
        end = node.get('end_index', 0)
        
        if start <= image['page'] <= end:
            if 'images' not in node:
                node['images'] = []
            
            node['images'].append({
                'page': image['page'],
                'index': image['index'],
                'path': image.get('path', ''),
                'width': image.get('width', 0),
                'height': image.get('height', 0),
                'description': image.get('description', '')
            })
        
        if 'nodes' in node:
            for child in node['nodes']:
                self._insert_image_to_tree(child, image)
    
    def get_images_for_node(self, node: Dict[str, Any]) -> List[Dict[str, Any]]:
        return node.get('images', [])
    
    def get_all_images(self, tree: Dict[str, Any]) -> List[Dict[str, Any]]:
        images = []
        self._collect_images(tree, images)
        return images
    
    def _collect_images(self, node: Dict[str, Any], images: List[Dict[str, Any]]):
        if 'images' in node:
            images.extend(node['images'])
        
        if 'nodes' in node:
            for child in node['nodes']:
                self._collect_images(child, images)
    
    def search_images(self, tree: Dict[str, Any], keyword: str) -> List[Dict[str, Any]]:
        results = []
        self._search_images_recursive(tree, keyword, results)
        return results
    
    def _search_images_recursive(self, node: Dict[str, Any], keyword: str, results: List[Dict[str, Any]]):
        if 'images' in node:
            for img in node['images']:
                if keyword.lower() in img.get('description', '').lower():
                    results.append(img)
        
        if 'nodes' in node:
            for child in node['nodes']:
                self._search_images_recursive(child, keyword, results)
    
    def add_image_description(self, tree: Dict[str, Any], page: int, index: int, description: str) -> bool:
        return self._add_description_recursive(tree, page, index, description)
    
    def _add_description_recursive(self, node: Dict[str, Any], page: int, index: int, description: str) -> bool:
        if 'images' in node:
            for img in node['images']:
                if img['page'] == page and img['index'] == index:
                    img['description'] = description
                    return True
        
        if 'nodes' in node:
            for child in node['nodes']:
                if self._add_description_recursive(child, page, index, description):
                    return True
        
        return False

def merge_structures_with_images(text_tree: Dict[str, Any], images: List[Dict[str, Any]]) -> Dict[str, Any]:
    import copy
    tree_copy = copy.deepcopy(text_tree)
    index = MultimodalIndex()
    return index.extend_tree_with_images(tree_copy, images)
